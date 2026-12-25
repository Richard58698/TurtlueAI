"""Faster speech for Qwen3-TTS: replaces the slow loop of its small decoder.

For every 0.08 s of sound the small decoder makes 15 steps. The library runs each one through the general
Hugging Face generate(), and nearly all the time goes to Python. Here the same math, with the same weights,
is recorded once as a CUDA graph and then replayed as a single command.
"""
from types import SimpleNamespace

import torch
import torch.nn.functional as F


class FastDecoder:
    def __init__(self, sub):
        self.sub, self.slow = sub, sub.generate
        self.layers, self.cfg = list(sub.model.layers), sub.config
        self.steps = self.cfg.num_code_groups - 1
        weight = sub.lm_head[0].weight
        self.device, self.dtype = weight.device, weight.dtype
        self.width = sub.model.codec_embedding[0].weight.shape[1]
        with torch.inference_mode():
            where = torch.arange(self.steps + 1, device=self.device)[None]
            cos, sin = sub.model.rotary_emb(torch.zeros(1, 1, 1, device=self.device, dtype=self.dtype), where)
            self.cos, self.sin = cos[:, None], sin[:, None]
        self.graphs = {}

    @staticmethod
    def norm(m, x):
        return m.weight * F.rms_norm(x.float(), x.shape[-1:], None, m.variance_epsilon).to(x.dtype)

    def turn(self, x, a, b):
        half = x.shape[-1] // 2
        return x * self.cos[:, :, a:b] + torch.cat((-x[..., half:], x[..., :half]), -1) * self.sin[:, :, a:b]

    def run(self, x, cache, a):
        """All layers for positions a..a+len(x); cache holds keys and values of earlier positions."""
        n = x.shape[1]
        for i, layer in enumerate(self.layers):
            at = layer.self_attn
            h = self.norm(layer.input_layernorm, x)
            shape = (1, n, -1, at.head_dim)
            q = self.turn(self.norm(at.q_norm, at.q_proj(h).view(shape)).transpose(1, 2), a, a + n)
            k = self.turn(self.norm(at.k_norm, at.k_proj(h).view(shape)).transpose(1, 2), a, a + n)
            v = at.v_proj(h).view(shape).transpose(1, 2)
            if cache[i] is not None:
                k, v = torch.cat((cache[i][0], k), 2), torch.cat((cache[i][1], v), 2)
            cache[i] = (k, v)
            r = at.num_key_value_groups
            if r > 1:
                k, v = k.repeat_interleave(r, 1), v.repeat_interleave(r, 1)
            y = F.scaled_dot_product_attention(q, k, v, is_causal=n > 1)
            x = x + at.o_proj(y.transpose(1, 2).reshape(1, n, -1))
            x = x + layer.mlp(self.norm(layer.post_attention_layernorm, x))
        return self.norm(self.sub.model.norm, x[:, -1:])

    def decode(self, x, noise, temperature, top_k):
        """noise is None: always the likeliest code. Otherwise sample among the top_k, as the library does."""
        sub, cache, codes = self.sub, [None] * len(self.layers), []
        for s in range(self.steps):
            h = self.run(sub.small_to_mtp_projection(x), cache, 0 if s == 0 else s + 1)
            logits = sub.lm_head[s](h)[:, -1].float()
            if noise is None:
                code = logits.argmax(-1, keepdim=True)
            else:
                best, ids = logits.topk(top_k, -1)
                code = ids.gather(-1, (best / temperature - noise[s : s + 1].log()).argmax(-1, keepdim=True))
            codes.append(code)
            if s + 1 < self.steps:
                x = sub.model.codec_embedding[s](code)
        return torch.cat(codes, -1)

    def record(self, sample, temperature, top_k):
        x = torch.zeros(1, 2, self.width, device=self.device, dtype=self.dtype)
        noise = torch.ones(self.steps, top_k, device=self.device) if sample else None
        for _ in range(2):
            self.decode(x, noise, temperature, top_k)
        torch.cuda.synchronize()
        graph = torch.cuda.CUDAGraph()
        with torch.cuda.graph(graph):
            out = self.decode(x, noise, temperature, top_k)
        return graph, x, noise, out

    @torch.inference_mode()
    def generate(self, inputs_embeds=None, max_new_tokens=None, do_sample=True, top_p=1.0, top_k=50,
                 temperature=1.0, **rest):
        if inputs_embeds.shape[:2] != (1, 2) or max_new_tokens != self.steps or (do_sample and (top_p or 1) < 1):
            return self.slow(inputs_embeds=inputs_embeds, max_new_tokens=max_new_tokens, do_sample=do_sample,
                             top_p=top_p, top_k=top_k, temperature=temperature, **rest)
        top_k = min(top_k or self.cfg.vocab_size, self.cfg.vocab_size)
        key = (bool(do_sample), temperature, top_k)
        if key not in self.graphs:
            self.graphs[key] = self.record(*key)
        graph, x, noise, out = self.graphs[key]
        x.copy_(inputs_embeds)
        if noise is not None:
            noise.exponential_()  # sampling by the Gumbel trick: same odds as a weighted random pick
        graph.replay()
        return SimpleNamespace(sequences=out.clone(), hidden_states=None)


def speed_up(tts):
    """Patch a loaded Qwen3TTSModel in place."""
    sub = tts.model.talker.code_predictor
    sub.generate = FastDecoder(sub).generate

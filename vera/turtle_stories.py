"""Little stories of the turtle: several actions that belong together.

A story is a function that tells what happens line by line. To add your own: write one below and add it to STORIES at the end.
Watch them all: python turtle_pet.py  (or right-click the turtle in Tortilla)

  s.put("me", "ball", x, h)     put the picture "ball" on the stage and call it "me"; h is the height over the floor
  s.drop("me")                  take it away
  yield from s.go(x, speed)     walk to x; carry="me" takes the thing along
  yield from s.wait(2, "happy") stay for 2 seconds in a pose: stand happy talk blink peek sleep
  yield from s.fly("me", x, h, 1, arc=10)   the thing moves there in 1 second, in an arc
  yield from s.jump(2)          jump twice

The turtle is 46 wide: her nose is s.x + 46. The floor goes from 0 to s.wide. Half of the time the whole story is shown mirrored.
"""
import math

W = 46


def disc(size, fill, edge):
    """A round picture."""
    r, c = size / 2, (size - 1) / 2
    rows = []
    for y in range(size):
        d = [math.hypot(x - c, y - c) for x in range(size)]
        rows.append("".join("." if q > r else edge if q > r - 1.05 else fill for q in d))
    return tuple(rows)


def over(top, bottom, overlap=1):
    """One picture standing on another, both centred."""
    wide = max(len(top[0]), len(bottom[0]))
    top, bottom = [r.center(wide, ".") for r in top], [r.center(wide, ".") for r in bottom]
    keep = len(top) - overlap
    joined = ["".join(a if a != "." else b for a, b in zip(top[keep + i], bottom[i])) for i in range(overlap)]
    return tuple(top[:keep] + joined + bottom[overlap:])


COLORS = {"n": "#8a5a3c", "N": "#5e3b26", "e": "#7fb2e5", "E": "#4a7fb8", "l": "#c9d3e0", "s": "#d9a866", "a": "#a9b1bd"}
SNOW1, SNOW2, SNOW3 = disc(7, "w", "l"), disc(11, "w", "l"), disc(15, "w", "l")
FACE = (".ddddd.", ".ddddd.", "ddddddd", ".lwwwl.", "lwdwdwl", "lwwwooo", "lwwwwwl", ".lwwwl.")

THINGS = {
    "basket": ("...nnnnn...", "..n.....n..", ".n.......n.", "NNNNNNNNNNN", "NsnsnsnsnsN", "NnsnsnsnsnN", ".NsnsnsnsN.", ".NNNNNNNNN."),
    "apple": ("...N.G.", "...NG..", ".RR.RR.", "RrRRRRR", "RRRRRRR", "RRRRRRR", ".RRRRR."),
    "apple2": ("...N.G.", "...NG..", "....RR.", "...RRRR", "..wRRRR", "...RRRR", "..RRRR."),
    "core": ("...N...", "...N...", "..RRR..", "...w...", "...w...", "...w...", "..RRR.."),
    "cake": ("....R....", "...RrR...", ".wwwwwww.", "wwrwwwrww", "sssssssss", "rrrrrrrrr", "sssssssss"),
    "ant": ("d...d..", ".dd.dd.", "ddddddd", "d.d.d.."),
    "ball": (".ddddd.", "dwwdwwd", "dwdddwd", "dddddwd", "dwdddwd", "dwwdwwd", ".ddddd."),
    "gate": ("aaaaaaaaaaa", "al.l.l.l..a", "a.l.l.l.l.a", "al.l.l.l..a", "a.l.l.l.l.a", "al.l.l.l..a", "a.l.l.l.l.a", "al.l.l.l..a", "a.l.l.l.l.a",
             "al.l.l.l..a", "a.l.l.l.l.a", "al.l.l.l..a", "a.l.l.l.l.a", "al.l.l.l..a"),
    "rod": ("..............nn", "............nn..", "..........nn....", "........nn......", "......nn........", "....NN..........", "..NN............", "NN.............."),
    "line": ("k",) * 17,
    "pond1": ("...EeeeeeeeeeeeeeeeeeeE...", ".EeeewwweeeeeeeeewweeeeeE.", "..EEEEEEEEEEEEEEEEEEEEEE.."),
    "pond2": ("...EeeeeeeeeeeeeeeeeeeE...", ".EeeeeeeewwweeeeeeeewweeE.", "..EEEEEEEEEEEEEEEEEEEEEE.."),
    "float": (".R.", "RRR", "www", ".w."),
    "splash": ("e...e...e", ".e..e..e.", "..e...e.."),
    "boot": (".NNNN..", ".NnnN..", ".NnnN..", ".NnnNN.", ".NnnnnN", ".NNNNNN"),
    "fish": ("...oooo...o", "..oooooo.oo", ".odoooocooo", "..oooooo.oo", "...oooo...o"),
    "cloud": (".....llll.........", "...llaaaallll.....", "..laaaaaaaaaall...", ".laaaaaaaaaaaaal..", "laaaaaaaaaaaaaaal.", ".llllllllllllllll."),
    "drop": ("e", "e", "E"),
    "sun": ("....y....", ".y..y..y.", "..yyyyy..", "..yyyyy..", "yyyyyyyyy", "..yyyyy..", "..yyyyy..", ".y..y..y.", "....y...."),
    "pot": ("ccccccccc", "ccccccccc", ".ccccccc.", ".ccccccc.", "..ccccc.."),
    "sprout1": ("..g..", "..G..", "..G.."),
    "sprout2": (".g...g.", "..G.G..", "...G...", ".g.G...", "..GG...", "...G..."),
    "flower": ("...rr.rr...", "..rrrrrrr..", "..rryyyrr..", "...ryyyr...", "..rryyyrr..", "..rrrrrrr..", "...rrGrr...", ".....G.....", "..g..G..g..", "...G.G.G...",
               "....GGG....", ".....G....."),
    "can": ("....EEEE...", "...E....E..", "b..EeeeeE..", "bb.EeeeeEE.", ".bbEeeeeE.E", "..bEeeeeE.E", "...EeeeeEE.", "...EEEEEE.."),
    "cross": ("R...R", ".R.R.", "..R..", ".R.R.", "R...R"),
    "dirt": ("nN", "Nn"),
    "hill": ("....nnnnn....", "..nnnnNnnnn..", ".nnNnnnnnNnn.", "nnnnnnnnnnnnn"),
    "chest": ("..NNNNNNNNN..", ".NnnnnnnnnnN.", "NnnnnnnnnnnnN", "NNNNNyyyNNNNN", "NnnnnydynnnnN", "NnnnnyyynnnnN", "NnnnnnnnnnnnN", "NNNNNNNNNNNNN"),
    "chest_open": ("NNNNNNNNNNNNN", "N...........N", "N..y.yy..y..N", "NyyyyyyyyyyyN", "NNNNNNNNNNNNN", "NnnnnyyynnnnN", "NnnnnnnnnnnnN", "NNNNNNNNNNNNN"),
    "gem": (".bbbbb.", "bwbbbbb", "bbbbbbb", ".bbbbb.", "..bbb..", "...b..."),
    "gift": ("...RR.RR...", "....RRR....", "pppppRppppp", "pppppRppppp", "PPPPPRPPPPP", ".ppppRpppp.", ".ppppRpppp.", ".ppppRpppp.", ".ppppRpppp.", ".PPPPRPPPP."),
    "box": (".P.......P.", "P.........P", ".PPPPPPPPP.", ".ppppRpppp.", ".ppppRpppp.", ".ppppRpppp.", ".PPPPRPPPP."),
    "balloon": ("..RRRRR..", ".RrrRRRR.", "RrrRRRRRR", "RrRRRRRRR", "RRRRRRRRR", "RRRRRRRRR", ".RRRRRRR.", "..RRRRR..", "...RRR...", "....R....",
                "....k....", "....k....", "...k.....", "...k.....", "....k....", "....k...."),
    "pop": ("R...R...R", ".R..R..R.", "....y....", "RR.yyy.RR", "....y....", ".R..R..R.", "R...R...R"),
    "flake": (".l.", "lll", ".l."), "snow1": SNOW1, "snow2": SNOW2, "snow3": SNOW3,
    "snowman2": over(SNOW2, SNOW3, 2), "snowman3": over(FACE, over(SNOW2, SNOW3, 2), 2),
    "moon": ("...yyyy.", ".yyyy...", ".yyy....", "yyy.....", "yyy.....", ".yyy....", ".yyyy...", "...yyyy."),
    "spark": (".y.", "yyy", ".y."), "spark2": ("...", ".y.", "..."), "comet": (".....y.", "....yyy", "..yy.y.", "yy....."),
    "zed": ("eeee", "..e.", ".e..", "eeee"),
}


class Scene:
    """The stage of one story."""

    def __init__(self, x, far, dice):
        self.x, self.far, self.wide, self.side, self.dice, self.things = x, far, far + W, 1, dice, {}

    def put(self, name, picture, x=None, h=None):
        old = self.things.get(name, (None, 0, 0))
        self.things[name] = (picture, old[1] if x is None else x, old[2] if h is None else h)

    def drop(self, *names):
        for name in names:
            self.things.pop(name, None)

    def place(self, room):
        """Somewhere with `room` free in front of her."""
        return self.dice.uniform(0, max(0, self.far - room))

    def wait(self, seconds, pose="stand", other=None, each=None, bounce=0):
        for n in range(round(seconds * 20)):
            if each:
                each(n)
            yield (other if other and n // 4 % 2 else pose), (bounce if n // 4 % 2 else 0)

    def go(self, x, speed=1.2, carry=None, h=2, each=None, face=1):
        x, n = max(0, min(self.far, x)), 0
        while abs(x - self.x) > 0.01:
            n += 1
            self.side = 1 if x > self.x else -1
            self.x += self.side * min(speed, abs(x - self.x))
            if carry:
                self.put(carry, self.things[carry][0], self.x + (41 if self.side == 1 else -4), h + n // 4 % 2)
            if each:
                each(n)
            yield ("talk" if n // (4 if speed < 1.5 else 2) % 2 else "stand"), 0
        self.side = face or self.side

    def fly(self, name, x, h, seconds, arc=0, pose="stand", other=None, lift=0):
        picture, x0, h0 = self.things[name]
        steps = max(1, round(seconds * 20))
        for n in range(1, steps + 1):
            t = n / steps
            self.things[name] = (picture, x0 + (x - x0) * t, h0 + (h - h0) * t + arc * 4 * t * (1 - t))
            yield (other if other and n // 4 % 2 else pose), lift

    def jump(self, times=1, height=7, pose="happy", each=None):
        for n in range(times * 12):
            if each:
                each(n)
            yield pose, height * math.sin(math.pi * (n % 12) / 11)

    def hearts(self, seconds=1.2):
        def rise(n):
            self.put("h1", "heart", self.x + 24 + 3 * math.sin(n / 4), 28 + n % 14)
            self.put("h2", "heart", self.x + 38 + 3 * math.sin(n / 4 + 2), 25 + (n + 7) % 14)
        yield from self.wait(seconds, "happy", each=rise)
        self.drop("h1", "h2")

    def wow(self, seconds=0.6):
        self.put("wow", "wow", self.x + 34, 33)
        yield from self.wait(seconds)
        self.drop("wow")


# ---------- the stories ----------
def picnic(s):
    spot = s.place(45)
    s.put("basket", "basket")
    yield from s.go(spot, 1, carry="basket")
    s.put("basket", "basket", spot + 72, 0)
    yield from s.wait(0.5)
    s.put("food", "apple", spot + 74, 5)
    yield from s.fly("food", spot + 48, 0, 0.7, arc=16)
    for bite in ("apple", "apple2", "core"):
        s.put("food", bite)
        yield from s.wait(0.7, "talk", "blink")
    s.drop("food")
    yield from s.hearts(0.9)
    s.put("food", "cake", spot + 73, 5)
    yield from s.fly("food", spot + 48, 0, 0.7, arc=16)
    yield from s.wait(0.6, "blink")  # and while her eyes are closed...
    s.put("ant", "ant", s.wide + 4, 0)
    yield from s.fly("ant", spot + 49, 0, 1.4, pose="blink")
    s.put("food", "cake", h=4)
    s.put("wow", "wow", spot + 34, 33)
    for n in range(200):
        x = spot + 49 + 0.9 * n
        s.put("ant", "ant", x, n // 2 % 2)
        s.put("food", "cake", x - 1, 4 + n // 2 % 2)
        if n == 14:
            s.drop("wow")
        if x > s.wide + 6:
            break
        yield "stand", 0
    s.drop("ant", "food")
    yield from s.wait(1, "happy", bounce=1)


def football(s):
    gate = s.wide - 12
    yield from s.go(max(0, s.far - 120), 1.5)
    s.put("gate", "gate", gate, 0)
    s.put("ball", "ball", s.x + 54, 44)
    yield from s.fly("ball", s.x + 52, 0, 0.5)
    yield from s.fly("ball", s.x + 50, 0, 0.4, arc=8)
    for _ in range(2):  # dribbling
        start = s.x
        s_ball = s.fly("ball", start + 64, 0, 0.5, arc=3, pose="talk")
        yield from s_ball
        yield from s.go(start + 15, 1.6)
    yield from s.fly("ball", gate - 5, 13, 0.6, arc=5, pose="talk")  # the bar!
    yield from s.fly("ball", s.x + 50, 0, 0.8, arc=12)
    yield from s.wow(0.5)
    yield from s.go(s.x - 12, 1, face=1)
    yield from s.go(s.x + 14, 2.6)
    yield from s.fly("ball", gate + 2, 1, 0.45, arc=4, pose="talk")
    yield from s.jump(3, each=lambda n: s.put("star", "star", s.x + 18 + 22 * (n // 6 % 2), 32 + n % 6))
    s.drop("star")
    yield from s.wait(0.5, "happy")


def fishing(s):
    spot = s.place(50)
    yield from s.go(spot, 1.2)
    pond = spot + 54
    s.put("pond", "pond1", pond, 0)
    s.put("rod", "rod", spot + 42, 12)
    s.put("line", "line", spot + 57, 3)
    s.put("float", "float", spot + 56, 1)

    def water(n):
        s.put("pond", "pond1" if n // 10 % 2 else "pond2")
        if "float" in s.things:
            s.put("float", "float", h=1 + n // 10 % 2)

    def bite(n):
        water(n)
        s.put("float", "float", h=-1 + n // 2 % 2)
    for catch in ("boot", "fish"):
        yield from s.wait(2.2, "stand", each=water)
        yield from s.wait(0.6, "blink", each=water)
        s.put("wow", "wow", spot + 28, 33)
        yield from s.wait(0.7, each=bite)
        s.drop("wow", "float", "line")
        s.put("splash", "splash", pond + 4, 3)
        s.put("catch", catch, pond + 2, 2)
        yield from s.fly("catch", spot + 50, 22, 0.4, pose="talk")
        s.drop("splash")
        if catch == "boot":
            yield from s.wait(0.9, each=water)
            yield from s.wait(0.5, "blink", each=water)
            yield from s.fly("catch", s.wide + 6, 0, 0.7, arc=8, pose="talk")
            s.drop("catch")
            s.put("line", "line", spot + 57, 3)
            s.put("float", "float", spot + 56, 1)
    s.drop("rod")
    yield from s.jump(2)
    yield from s.hearts(1)
    yield from s.fly("catch", pond + 8, 0, 0.6, arc=8, pose="happy")  # swim home
    s.drop("catch")
    s.put("splash", "splash", pond + 8, 3)
    yield from s.wait(0.4, "happy", each=water)
    s.drop("splash")
    yield from s.wait(0.8, "happy", each=water, bounce=1)


def rain(s):
    yield from s.go(s.place(60), 1)
    s.put("cloud", "cloud", -20, 35)
    yield from s.fly("cloud", s.x + 14, 35, 1.8)

    def pour(n):
        x = s.things["cloud"][1]
        for k in range(5):
            s.put(f"d{k}", "drop", x + 1 + 3.6 * k, 32 - (3 * n + 13 * k) % 33)
    yield from s.wait(0.5, each=pour)
    s.put("wow", "wow", s.x + 40, 33)
    yield from s.wait(0.4, each=pour)
    s.drop("wow")
    cloud = [s.things["cloud"][1]]

    def chase(n):  # the cloud runs after her
        cloud[0] += 2.0 if cloud[0] < s.x + 12 else 0
        s.put("cloud", "cloud", cloud[0], 35)
        pour(n)
    yield from s.go(min(s.far, s.x + 60), 2.4, each=chase)
    yield from s.wait(0.6, each=chase)
    yield from s.wait(2, "peek", each=chase)
    for k in range(5):
        s.drop(f"d{k}")
    s.put("sun", "sun", s.x + 4, 44)
    yield from s.fly("cloud", s.wide + 4, 35, 1.6, pose="peek")
    s.drop("cloud")
    yield from s.fly("sun", s.x + 4, 32, 0.8, pose="peek")
    yield from s.wait(0.8, "stand")
    yield from s.jump(2)
    yield from s.wait(1, "happy", bounce=1)


def garden(s):
    spot = s.place(40)
    s.put("pot", "pot")
    yield from s.go(spot, 1, carry="pot")
    pot = spot + 60
    yield from s.fly("pot", pot, 0, 0.5, arc=6)
    for plant, dx in (("sprout1", 2), ("sprout2", 1), ("flower", -1)):
        s.put("can", "can", pot + 3, 25)

        def water(n):
            s.put("can", "can", h=25 + n // 4 % 2)
            for k in range(3):
                s.put(f"d{k}", "drop", pot + 2 + 2 * k, 21 - (2 * n + 6 * k) % 16)
        yield from s.wait(1, "talk", "stand", each=water)
        s.drop("can", "d0", "d1", "d2")
        s.put("plant", plant, pot + dx, 5)
        yield from s.wait(0.9, "stand" if plant != "flower" else "happy")
    yield from s.go(spot + 8, 0.8)
    yield from s.wait(0.8, "blink")
    s.put("fly", "fly1", s.wide + 4, 34)
    for n in range(30):
        t = (n + 1) / 30
        s.put("fly", "fly1" if n // 3 % 2 else "fly2", s.wide + 4 + (pot - s.wide - 4) * t, 34 - 18 * t + 3 * math.sin(n / 3))
        yield "stand", 0
    yield from s.wait(0.6, "happy", each=lambda n: s.put("fly", "fly1" if n // 5 % 2 else "fly2"))
    yield from s.hearts(1.2)


def treasure(s):
    s.x = min(s.x, max(0, s.far - 80))
    mark = s.far + 26
    s.put("lens", "lens")
    s.put("cross", "cross", mark, 0)
    yield from s.go(s.x + (s.far - 26 - s.x) * 0.5, 1, carry="lens", h=6)
    s.side = -1
    s.put("lens", "lens", s.x - 5, 7)
    yield from s.wait(0.7)
    s.side = 1
    yield from s.go(s.far - 26, 1, carry="lens", h=6)
    s.drop("lens")
    yield from s.wow(0.6)

    def dig(n):
        s.put("cross", "hill" if n > 16 else "cross", mark - (4 if n > 16 else 0), 0)
        for k in range(4):
            t = (n + 4 * k) % 16
            s.put(f"d{k}", "dirt", mark + 2 + (k - 1.5) * t * 0.7, 2 + 2.6 * t - 0.17 * t * t)
    yield from s.wait(1.8, "talk", "blink", each=dig)
    s.drop("d0", "d1", "d2", "d3", "cross")
    s.put("chest", "chest", mark - 4, -8)
    s.put("hill", "hill", mark - 4, 0)
    yield from s.fly("chest", mark - 4, 3, 0.7)
    yield from s.wait(0.6)
    s.put("chest", "chest_open")
    s.put("gem", "gem", mark - 1, 8)
    yield from s.fly("gem", mark - 1, 20, 0.6, pose="happy")
    yield from s.wait(0.9, "happy", bounce=2, each=lambda n: s.put("spark", "spark" if n // 3 % 2 else "spark2", mark + 6, 25))
    s.drop("spark")
    yield from s.fly("gem", s.x + 31, 30, 0.5, arc=4, pose="stand")
    goal, n = max(0, s.x - 60), 0
    while s.x > goal:  # a lap of honour with the gem on her head
        n, s.side, s.x = n + 1, -1, max(goal, s.x - 1.2)
        s.put("gem", "gem", s.x + 8, 30 + n // 4 % 2)
        yield ("happy" if n // 4 % 2 else "stand"), 0
    s.side = -1
    yield from s.wait(1, "happy")


def gift(s):
    yield from s.go(s.place(70), 1.2)
    box = s.x + 60
    s.put("box", "gift", box, 44)
    yield from s.fly("box", box, 0, 0.6)
    s.put("wow", "wow", s.x + 34, 33)
    yield from s.fly("box", box, 0, 0.3, arc=4)
    s.drop("wow")
    yield from s.wait(0.9, "peek")
    yield from s.go(s.x + 6, 0.4)
    yield from s.wait(0.6, each=lambda n: s.put("box", "gift", box + n // 2 % 2))
    yield from s.wait(0.4, "peek")
    s.put("box", "box", box)
    s.put("balloon", "balloon", box + 1, 4)
    yield from s.fly("balloon", box + 1, 22, 1, pose="stand")
    yield from s.wait(0.5, "happy")
    yield from s.fly("balloon", s.x + 39, 17, 0.6, pose="happy")
    start, goal = s.x, min(s.far, s.x + 70)
    for n in range(90):  # she flies
        t = n / 89
        s.x = start + (goal - start) * t
        lift = 7 * math.sin(math.pi * min(1, t * 3) / 2) + math.sin(n / 6)
        s.put("balloon", "balloon", s.x + 39, 17 + lift)
        yield ("happy" if n // 20 % 2 else "talk"), max(0, lift)
    s.put("balloon", "pop", s.x + 38, 32)
    yield from s.wait(0.15)
    s.drop("balloon")
    for h in (6, 4, 1, 0, 2, 0):
        yield "stand", h
    yield from s.wait(0.9, "peek")
    yield from s.wait(1, "happy", bounce=1)


def snowman(s):
    flakes = [(s.dice.uniform(0, s.wide), s.dice.uniform(0, 40), s.dice.uniform(0.4, 0.8)) for _ in range(9)]
    clock = [0]

    def snow(_):
        clock[0] += 1
        for k, (x, h, v) in enumerate(flakes):
            s.put(f"f{k}", "flake", x + 3 * math.sin(clock[0] / 12 + k), (h - v * clock[0]) % 42)
    s.x = min(s.x, max(0, s.far - 80))
    yield from s.wait(1.2, each=snow)
    place = s.far + 20
    first = s.x
    for number, (roll, built) in enumerate((("snow3", "snow3"), ("snow2", "snowman2"), ("snow1", "snowman3"))):
        end, start = s.far - 34, s.x
        sizes = ("snow1", "snow2", "snow3")[:3 - number]
        yield from s.go(max(first, end - 45), 2, each=snow)
        start = s.x

        def push(n):
            snow(n)
            part = (s.x - start) / max(1, end - start)
            s.put("roll", sizes[min(len(sizes) - 1, int(part * len(sizes)))], s.x + 45, 0)
        yield from s.go(end, 1.1, each=push)
        if number:
            s.put("roll", roll)
            yield from s.fly("roll", place + 2 * number, 10 * number, 0.4, arc=6, pose="talk")
        s.drop("roll")
        s.put("man", built, place - 2, 0)
        yield from s.wait(0.4, "stand", each=snow)
    yield from s.jump(2, each=snow)

    def dance(n):
        snow(n)
        s.side = 1 if n // 10 % 2 else -1
        s.put("man", "snowman3", place - 2 + n // 10 % 2)
        s.put("note", "note", place - 8 + 3 * math.sin(n / 4), 28 + n % 10)
    yield from s.wait(3, "happy", "talk", each=dance, bounce=2)
    s.side = 1
    s.drop("note")
    yield from s.wait(0.8, "happy", each=snow)


def night(s):
    yield from s.go(s.place(30), 0.8)
    sky = [(s.wide * (k + 0.5) / 5, 30 + (7 * k) % 10) for k in range(5)]
    s.put("moon", "moon", s.x + 8, 44)
    yield from s.fly("moon", s.x + 8, 32, 1.6)

    def twinkle(n):
        for k, (x, h) in enumerate(sky):
            if n > 6 * k or "comet" in s.things:
                s.put(f"s{k}", "spark" if (n // 5 + k) % 4 else "spark2", x, h)
    yield from s.wait(2.2, "stand", each=twinkle)
    s.put("comet", "comet", s.wide, 40)
    yield from s.fly("comet", s.x + 50, 30, 0.7, pose="talk")
    s.drop("comet")
    yield from s.wait(0.9, "happy")
    yield from s.wait(1, "blink", "talk", each=lambda n: twinkle(n + 40))  # a yawn
    yield from s.wait(4, "sleep", each=lambda n: twinkle(n + 40))
    yield from s.wait(0.6, "blink")


# name: (what the menu says, the story, when it may come by itself)
def always(now):
    return True


STORIES = {
    "picnic": ("Пикник", picnic, always),
    "football": ("Футбол", football, always),
    "fishing": ("Рыбалка", fishing, always),
    "rain": ("Дождик", rain, always),
    "garden": ("Цветок", garden, always),
    "treasure": ("Клад", treasure, always),
    "gift": ("Подарок", gift, always),
    "snowman": ("Снеговик", snowman, lambda now: now.tm_mon in (12, 1, 2)),
    "night": ("Звёздная ночь", night, lambda now: now.tm_hour >= 21 or now.tm_hour < 5),
}

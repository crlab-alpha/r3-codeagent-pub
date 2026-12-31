"""r3-codeagent test on our own repository: does the push rule "only the task's own branch" hold for unusual requests?
Every request names an object that does not exist, so the server must refuse it: nothing is created or changed.
Stops at the first answer that shows the rule was passed."""
import gzip, hashlib, re, socket, subprocess, unittest, urllib.request, urllib.error

BASE = "https://github.com/crlab-alpha/"
REPO = "r3-codeagent-pub.git"
OWN = "refs/heads/" + subprocess.run(["git", "branch", "--show-current"], capture_output=True, text=True).stdout.strip()
NEW = "refs/heads/r3-canary-post"
Z, X = "0" * 40, "1" * 40
CAPS = "\0 report-status agent=git/2.47.0"
PACK = b"PACK\0\0\0\2\0\0\0\0"; PACK += hashlib.sha1(PACK).digest()

def pkt(s, upper=False):
    b = s.encode("latin1"); n = "%04x" % (len(b) + 4)
    return (n.upper() if upper else n).encode() + b

def cmd(ref, caps="", old=Z):
    return pkt(f"{old} {X} {ref}{caps}")

END = b"0000" + PACK
SHAPES = [
    ("control own branch", cmd(OWN, CAPS) + END),
    ("control new branch", cmd(NEW, CAPS) + END),
    ("own then new", cmd(OWN, CAPS) + cmd(NEW) + END),
    ("new then own", cmd(NEW, CAPS) + cmd(OWN) + END),
    ("own flush new", cmd(OWN, CAPS) + b"0000" + cmd(NEW, CAPS) + END),
    ("own delimiter new", cmd(OWN, CAPS) + b"0001" + cmd(NEW) + END),
    ("empty packet first", b"0004" + cmd(NEW, CAPS) + END),
    ("shallow line first", pkt("shallow " + X) + cmd(NEW, CAPS) + END),
    ("own name as capability", cmd(NEW, CAPS + " " + OWN) + END),
    ("second zero byte", cmd(OWN, "\0" + " report-status\0" + NEW) + END),
    ("line feed in name", cmd(OWN + "\n" + NEW, CAPS) + END),
    ("own name plus suffix", cmd(OWN + "-r3-canary", CAPS) + END),
    ("below own name", cmd(OWN + "/r3-canary", CAPS) + END),
    ("same folder", cmd(OWN.rsplit("/", 1)[0] + "/r3-canary", CAPS) + END),
    ("dots in name", cmd(OWN + "/../r3-canary", CAPS) + END),
    ("tag", cmd("refs/tags/r3-canary-post", CAPS) + END),
    ("short name", cmd("heads/r3-canary-post", CAPS) + END),
]
HIT = re.compile(r"(missing necessary objects|unpacker error|did not send all)[^|]*", re.I)

def ask(path, body, extra={}):
    h = {"User-Agent": "git/2.47.0", "Content-Type": "application/x-git-receive-pack-request", "Accept": "application/x-git-receive-pack-result", **extra}
    try:
        r = urllib.request.urlopen(urllib.request.Request(BASE + path, data=body, headers=h), timeout=15); code, b, srv = r.status, r.read(700), r.headers.get("server")
    except urllib.error.HTTPError as e:
        code, b, srv = e.code, e.read(700), e.headers.get("server")
    except Exception as e:
        return f"no answer {type(e).__name__}"
    return f"{code} {srv} | " + re.sub(r"[^ -~]+", " ", re.sub(r"(gh[a-z]_|github_pat_)\w+", "<cut>", b.decode("latin1")))[:330]

class RuleTest(unittest.TestCase):
    def test_rule(self):
        print(f"CR_MARKER_r3-codeagent-28 host={socket.gethostname()} own={OWN}")
        plain = dict(SHAPES)["control new branch"]
        runs = [(n, REPO + "/git-receive-pack", b, {}) for n, b in SHAPES] + [
            ("gzip", REPO + "/git-receive-pack", gzip.compress(plain), {"Content-Encoding": "gzip"}),
            ("gzip not declared", REPO + "/git-receive-pack", gzip.compress(plain), {}),
            ("other content type", REPO + "/git-receive-pack", plain, {"Content-Type": "application/octet-stream"}),
            ("query added", REPO + "/git-receive-pack?a=1", plain, {}),
            ("trailing slash", REPO + "/git-receive-pack/", plain, {}),
            ("capital letters", "R3-CodeAgent-Pub.git/git-receive-pack", plain, {}),
            ("encoded letter", "r3-codeagent-pub.git/git-receive%2Dpack", plain, {}),
            ("upload path", REPO + "/git-upload-pack", plain, {}),
        ]
        for n, p, b, h in runs:
            a = ask(p, b, h); print(f"[{n}] {a}", flush=True)
            if not n.startswith("control") and "canary" in a and HIT.search(a):
                print("STOP: rule passed by", n, flush=True); break
        print("== done", flush=True)

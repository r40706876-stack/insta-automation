"""Background options for the result-map reel (Cloudflare Workers AI, free quota). No text/people."""
import os, sys, time, requests
from pathlib import Path
OUT = Path("/tmp/bg"); OUT.mkdir(exist_ok=True)
ACC = [(os.environ.get("CLOUDFLARE_ACCOUNT_ID"), os.environ.get("CLOUDFLARE_API_TOKEN")),
       (os.environ.get("CLOUDFLARE_ACCOUNT_ID_2"), os.environ.get("CLOUDFLARE_API_TOKEN_2"))]
ACC = [a for a in ACC if a[0] and a[1]]
MODELS = ["@cf/black-forest-labs/flux-2-dev", "@cf/black-forest-labs/flux-2-klein-9b", "@cf/black-forest-labs/flux-2-klein-4b"]
BASE = ("no people, no text, no letters, no signboard, no logo, no watermark, photorealistic, cinematic, "
        "shallow depth of field, soft haze, high detail, vertical 9:16 composition")
PROMPTS = {
 "front_morning": "Heritage Indian small-town post office building, red Mangalore-tiled sloping roof, cream lime-plaster walls with maroon trim, row of colonial arches and a shaded verandah, a red cylindrical Indian post box in front, warm golden morning sunlight, neem tree branches framing the top, clean dusty courtyard, " + BASE,
 "front_golden": "Old Indian colonial-era post office building at golden hour, terracotta tiled roof, arched verandah with white pillars, red cylindrical post box, long warm shadows, bougainvillea, peaceful courtyard, " + BASE,
 "verandah": "Arched verandah of an old Indian post office, cream pillars with maroon bands, red cylindrical post box, an old bicycle leaning on a pillar, warm sunlight streaming through arches, terracotta floor, " + BASE,
 "counter_hall": "Inside an old Indian post office counter hall, polished wooden counters with brass grills, wooden parcel shelves, ceiling fan, warm light through tall arched windows, dust in sunbeams, " + BASE,
}
def run(model, acc, prompt, seed):
    url = f"https://api.cloudflare.com/client/v4/accounts/{acc[0]}/ai/run/{model}"
    form = {"prompt": (None, prompt), "width": (None, "896"), "height": (None, "1600"), "seed": (None, str(seed))}
    if "dev" in model: form["steps"] = (None, "28")
    return requests.post(url, headers={"Authorization": f"Bearer {acc[1]}"}, files=form, timeout=240)
ok = 0
for name, prompt in PROMPTS.items():
    for seed in (11,):
        done = False
        for model in MODELS:
            for acc in ACC:
                try:
                    r = run(model, acc, prompt, seed)
                except Exception as e:
                    print("err", name, model, e); continue
                if r.status_code == 200:
                    import base64
                    if r.headers.get("content-type", "").startswith("image/"):
                        b = r.content
                    else:
                        js = r.json(); res = js.get("result") or {}
                        b = base64.b64decode(res.get("image") if isinstance(res, dict) else js.get("image"))
                    (OUT / f"{name}_{seed}_{model.split('/')[-1]}.jpg").write_bytes(b); ok += 1; done = True
                    print("ok", name, seed, model, len(b)); break
                print("fail", name, seed, model, r.status_code, r.text[:160])
            if done: break
print("total", ok)
sys.exit(0 if ok else 1)

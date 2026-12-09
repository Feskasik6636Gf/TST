import sys, shutil, time
from gradio_client import Client, handle_file
c = Client("trellis-community/TRELLIS")
for n in sys.argv[1:]:
    t = time.time()
    try:
        c.predict(api_name="/start_session")
        img = c.predict(handle_file(f"crops/{n}.png"), api_name="/preprocess_image")
        p = img["path"] if isinstance(img, dict) else img
        r = c.predict(handle_file(p), [], 0, 7.5, 12, 3.0, 12, "stochastic", 0.95, 1024, api_name="/generate_and_extract_glb")
        glb = r[2] if not isinstance(r[2], dict) else r[2]["path"]
        shutil.copy(glb, f"{n}.glb"); print("OK", n, round(time.time() - t), "s", flush=True)
    except Exception as e:
        print("FAIL", n, type(e).__name__, str(e)[:300], flush=True)

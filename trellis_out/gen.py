import sys, shutil, time
from gradio_client import Client, handle_file
c = Client("microsoft/TRELLIS.2", token="proxy-injected")
for n in sys.argv[1:]:
    t = time.time()
    try:
        c.predict(api_name="/start_session")
        img = c.predict(handle_file(f"crops/{n}.png"), api_name="/preprocess_image")
        p = img["path"] if isinstance(img, dict) else img
        glb = c.predict(handle_file(p), 0, "512", 7.5, 0.7, 8, 5.0, 7.5, 0.5, 8, 3.0, 1.0, 0.0, 8, 3.0, 100000, 1024, api_name="/generate_glb")
        shutil.copy(glb, f"{n}.glb"); print("OK", n, round(time.time() - t), "s", flush=True)
    except Exception as e:
        print("FAIL", n, type(e).__name__, str(e)[:300], flush=True)

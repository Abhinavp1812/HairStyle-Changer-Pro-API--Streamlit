# app.py (professional, integrated logo, no number-of-outputs)
import time
import requests
import streamlit as st
from typing import Dict, List, Optional
from pathlib import Path

# =========================================
# PAGE / THEME
# =========================================
st.set_page_config(
    page_title="Style Lounge — Virtual Hairstyle & Hair Color Try-On",
    page_icon="",
    layout="wide",
)

CUSTOM_CSS = """
<style>
body { background-color: #0f1116; color: #f0f0f5; font-family: "Segoe UI", sans-serif; }
h1, h2, h3, h4 { color: #f9f9fb; }
.stButton>button {
  background: linear-gradient(135deg, #6b8cff, #8a63ff); color: white; border-radius: 10px;
  padding: 0.6rem 1rem; border: none; font-weight: 600;
}
.stButton>button:hover { background: linear-gradient(135deg, #8a63ff, #6b8cff); }
.result-card {
  border: 1px solid #2a2f45; border-radius: 12px; padding: 0.8rem; margin-bottom: 1rem; background: #1c1f2e;
}
.info-card {
  border: 1px solid #2a2f45; border-radius: 12px; padding: 0.8rem; margin: 0.8rem 0; background: #151827;
}
</style>
"""
st.markdown(CUSTOM_CSS, unsafe_allow_html=True)

# =========================================
# LOGO (integrated)
# =========================================
ASSETS_DIR = Path(__file__).parent / "assets"
LOGO_PATH = ASSETS_DIR / "logo.png"  # place your logo here

if LOGO_PATH.exists():
    st.image(str(LOGO_PATH), width=150)
else:
    st.warning("Logo not found. Place 'assets/logo.png' to display the brand logo.")

st.title("Style Lounge — Hairstyle & Hair Color Try-On")
st.write(
    "Upload a portrait, select a hairstyle and hair color, and preview AI-generated results using the Hairstyle Changer Pro API (AI Lab Tools on RapidAPI)."
)

# =========================================
# DATA (Styles & Colors)
# =========================================
HAIRSTYLES: Dict[str, List[str]] = {
    "Male": [
        "BuzzCut","UnderCut","Pompadour","SlickBack","CurlyShag","WavyShag","FauxHawk",
        "Spiky","CombOver","HighTightFade","ManBun","Afro","LowFade","UndercutLongHair",
        "TwoBlockHaircut","TexturedFringe","BluntBowlCut","LongWavyCurtainBangs",
        "MessyTousled","CornrowBraids","LongHairTiedUp","Middle-parted"
    ],
    "Female": [
        "ShortPixieWithShavedSides","ShortNeatBob","DoubleBun","Updo","Spiked","bowlCut",
        "Chignon","PixieCut","SlickedBack","LongCurly","CurlyBob","StackedCurlsInShortBob",
        "WavyFrenchBobVibesfrom1920","BobCut","ShortTwintails","ShortCurlyPixie","LongStraight",
        "LongWavy","FishtailBraid","TwinBraids","Ponytail","Dreadlocks","Cornrows",
        "ShoulderLengthHair","LooseCurlyAfro","LongTwintails","LongHimeCut","BoxBraids"
    ]
}

# =========================================
# REFERENCE GALLERIES
# =========================================
WOMEN_DIR = ASSETS_DIR / "hairstyles_women"
MEN_DIR = ASSETS_DIR / "hairstyles_men"
COLORS_DIR = ASSETS_DIR / "colors"

def show_image_grid(folder_path: Path, cols: int = 3):
    imgs = sorted(
        list(folder_path.glob("*.jpg")) +
        list(folder_path.glob("*.jpeg")) +
        list(folder_path.glob("*.png")) +
        list(folder_path.glob("*.webp"))
    )
    if not imgs:
        st.info("No images found in this section.")
        return
    columns = st.columns(cols)
    for i, img in enumerate(imgs):
        with columns[i % cols]:
            st.image(str(img), caption=img.stem, use_container_width=True)

# =========================================
# SIDEBAR — API CONFIGURATION
# =========================================
def read_secret(path: List[str], default: Optional[str] = None) -> Optional[str]:
    try:
        cur = st.secrets
        for k in path:
            cur = cur[k]
        return cur
    except Exception:
        return default

with st.sidebar:
    st.header("API Configuration")

    use_manual = st.toggle(
        "Enter RapidAPI key manually",
        value=False,
        help="Disable this to use .streamlit/secrets.toml if available."
    )

    if "api_cfg" not in st.session_state:
        st.session_state.api_cfg = {}

    if use_manual:
        api_key = st.text_input(
            "X-RapidAPI-Key",
            type="password",
            placeholder="Paste your RapidAPI key",
            value=st.session_state.api_cfg.get("key", "")
        )
        host = st.text_input(
            "X-RapidAPI-Host",
            value=st.session_state.api_cfg.get("host", "hairstyle-changer-pro.p.rapidapi.com")
        )
        create_path = st.text_input(
            "Create Path",
            value=st.session_state.api_cfg.get("create_path", "/facebody/editing/hairstyle-pro")
        )
        query_path = st.text_input(
            "Query Path",
            value=st.session_state.api_cfg.get("query_path", "/api/rapidapi/query-async-task-result")
        )

        if st.button("Save API Settings"):
            st.session_state.api_cfg.update({
                "key": api_key.strip(),
                "host": host.strip(),
                "create_path": create_path.strip(),
                "query_path": query_path.strip(),
            })
            st.success("API settings saved to session (not persisted on disk).")

    else:
        api_key = read_secret(["rapidapi", "key"], "")
        host = read_secret(["rapidapi", "host"], "hairstyle-changer-pro.p.rapidapi.com")
        create_path = read_secret(["rapidapi", "create_path"], "/facebody/editing/hairstyle-pro")
        query_path = read_secret(["rapidapi", "query_path"], "/api/rapidapi/query-async-task-result")
        st.session_state.api_cfg.update({
            "key": api_key,
            "host": host,
            "create_path": create_path,
            "query_path": query_path,
        })

# Effective endpoints
RAPID_KEY = st.session_state.api_cfg.get("key", "")
RAPID_HOST = st.session_state.api_cfg.get("host", "hairstyle-changer-pro.p.rapidapi.com")
CREATE_JOB_ENDPOINT = f"https://{RAPID_HOST}{st.session_state.api_cfg.get('create_path','/facebody/editing/hairstyle-pro')}"
QUERY_JOB_ENDPOINT  = f"https://{RAPID_HOST}{st.session_state.api_cfg.get('query_path','/api/rapidapi/query-async-task-result')}"

# =========================================
# API HELPERS
# =========================================
def create_job(image_bytes: bytes, hairstyle: str, color: Optional[str]) -> dict:
    headers = {"X-RapidAPI-Key": RAPID_KEY, "X-RapidAPI-Host": RAPID_HOST}
    data = {"task_type": "async", "auto": "1", "hair_style": hairstyle, "image_size": "1"}  # always 1 output
    if color:
        data["color"] = color
    files = {"image": ("upload.jpg", image_bytes, "image/jpeg")}
    resp = requests.post(CREATE_JOB_ENDPOINT, headers=headers, data=data, files=files, timeout=60)
    return resp.json()

def query_job(task_id: str) -> dict:
    headers = {"X-RapidAPI-Key": RAPID_KEY, "X-RapidAPI-Host": RAPID_HOST}
    params = {"task_id": task_id}
    resp = requests.get(QUERY_JOB_ENDPOINT, headers=headers, params=params, timeout=60)
    return resp.json()

# =========================================
# TABS: TRY-ON | REFERENCE GALLERY
# =========================================
tab_tryon, tab_gallery = st.tabs(["Try-On", "Reference Gallery"])

with tab_tryon:
    left, right = st.columns([1, 2], gap="large")

    with left:
        st.subheader("Options")
        gender = st.radio("Select gender", ["Male", "Female"], horizontal=True)
        hairstyle = st.selectbox("Select hairstyle", HAIRSTYLES[gender], index=0)

        color_choice = st.selectbox("Optional color", ["(none)", "blonde","platinumBlonde","brown","lightBrown",
                                                       "blue","lightBlue","purple","lightPurple",
                                                       "pink","black","white","grey","silver",
                                                       "red","orange","green","gradient",
                                                       "multicolored","darkBlue","burgundy","darkGreen"], index=0)
        color = None if color_choice == "(none)" else color_choice

        uploaded_file = st.file_uploader("Upload a face photo", type=["jpg","jpeg","png","webp"])
        if uploaded_file:
            st.image(uploaded_file, caption="Preview (scaled)", width=280)

        disabled = not uploaded_file or not RAPID_KEY
        if not RAPID_KEY:
            st.warning("Enter your RapidAPI key in the sidebar to enable generation.")

        generate = st.button("Generate Hairstyle", disabled=disabled)

    with right:
        st.subheader("Results")
        if uploaded_file and generate and RAPID_KEY:
            file_bytes = uploaded_file.read()
            with st.status("Submitting job to Hairstyle Changer Pro API...", expanded=True) as status:
                try:
                    resp = create_job(file_bytes, hairstyle, color)
                except Exception as e:
                    st.error(f"Failed to create job: {e}")
                    st.stop()

                if "task_id" not in resp:
                    st.error("Failed to create job. Raw response:")
                    st.json(resp)
                else:
                    task_id = resp["task_id"]
                    st.write(f"Task ID: {task_id}")
                    status.update(label="Polling for results...", state="running")

                    start = time.time()
                    while True:
                        try:
                            result = query_job(task_id)
                        except Exception as e:
                            st.error(f"Query error: {e}")
                            break

                        status_code = result.get("task_status")  # 0/1 processing, 2 success, others = error
                        if status_code == 2:
                            images = result.get("data", {}).get("images", [])
                            if not images:
                                st.warning("Task completed but no images were returned.")
                            else:
                                st.success("Hairstyle generated successfully.")
                                grid = st.columns(2)
                                for i, url in enumerate(images):
                                    with grid[i % 2]:
                                        st.markdown('<div class="result-card">', unsafe_allow_html=True)
                                        st.image(url, caption=f"Result {i+1}", use_container_width=True)
                                        try:
                                            img_bytes = requests.get(url, timeout=60).content
                                            st.download_button("Download", img_bytes, file_name=f"result_{i+1}.jpg")
                                        except Exception:
                                            st.info("Open the image in a new tab to save if download fails.")
                                        st.markdown('</div>', unsafe_allow_html=True)
                            break

                        elif status_code in [0, 1]:
                            st.write("Still processing...")
                        else:
                            st.error("Error returned from API:")
                            st.json(result)
                            break

                        if time.time() - start > 180:
                            st.error("Timed out waiting for result (3 minutes). Try again.")
                            break

                        time.sleep(5)

with tab_gallery:
    st.subheader("Reference Gallery")
    with st.expander("Hairstyles for Women", expanded=True):
        show_image_grid(WOMEN_DIR, cols=3)
    with st.expander("Hairstyles for Men", expanded=True):
        show_image_grid(MEN_DIR, cols=3)
    with st.expander("Hair Colors", expanded=True):
        show_image_grid(COLORS_DIR, cols=6)

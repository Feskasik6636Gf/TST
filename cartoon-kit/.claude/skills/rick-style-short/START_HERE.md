# Start here

You have three things:

1. **The research** (`Cartoon_Shorts_Research.pdf`): 31 cartoon shorts with 300 million views, measured. What the hits do, what the flops do.
2. **The system** (`Cartoon_Shorts_System.pdf`): how a short gets made, step by step, with the camera and animation numbers.
3. **The skill** (`rick-style-short`): the folder you give Claude Code so it follows all of it.

## Install the skill

You need [Claude Code](https://claude.com/claude-code), [Blender 5.2](https://www.blender.org/download/), Python 3 and ffmpeg. I built this on Windows with an NVIDIA card.

1. Unzip the download.
2. Make a folder for your project, for example `C:\cartoon-kit`.
3. Put `rick-style-short` in `C:\cartoon-kit\.claude\skills\`.
4. Copy what is inside `rick-style-short\kit` into `C:\cartoon-kit`.
5. Install the Python parts:

```
pip install numpy pillow scipy opencv-python faster-whisper
```

6. Open Claude Code in `C:\cartoon-kit` and say:

```
Use the rick-style-short skill. I want to make a cartoon short about a true story. Start with phase 1.
```

Using another folder? Run this once from it, so the scripts know where they live:

```
python set_root.py
```

## What is not in here

- **Textures, skies and props.** They are free on Poly Haven. The skill downloads them for you (about 231 MB) after asking.
- **The cow.** It is a free model by Quaternius. Get an animated cow from quaternius.com and save it as `rick-match/assets/dl_cow/quaternius_cow.glb`.
- **Voice, music and sound.** Use your own voice or any voice tool. Sounds come from freesound.org.
- **The finished Salted Cows pictures.** Its scripts are here to learn from, but its painted signs and props are not, so it will not render as is. You are making your own story anyway.

## Be ready for this

A short takes real render time. Mine took about 5 hours overnight at full size. Test small first, the skill does this for you.

Make your own story and characters. In the research, copies of somebody else's stories got almost no views.

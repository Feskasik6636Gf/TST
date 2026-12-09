"""Generates .github/workflows/render.yml: one matrix job per chunk of frames, then one job that joins, mixes voice, burns captions."""
import json, sys
TEST = "--test" in sys.argv
NF = {1: 118, 2: 103, 3: 365, 4: 221, 5: 206, 6: 370, 7: 245, 8: 228}
CH = 80
inc = []
for s, n in NF.items():
    k = -(-n // CH); step = -(-n // k)
    for i in range(k):
        a = i * step + 1; b = min(n, (i + 1) * step)
        inc.append(dict(scene=s, a=a, b=b, name="s%d_%04d" % (s, a)))
y = """name: render-potato
on:
  push:
    paths: ["render.trigger"]
    branches: ["claude/new-session-c7m8yg"]
permissions:
  contents: write
jobs:
  render:
    runs-on: ubuntu-latest
    timeout-minutes: 340
    strategy:
      fail-fast: false
      max-parallel: 20
      matrix:
        include:
"""
for c in ([dict(scene=1, a=1, b=3, name='s1_0001')] if TEST else inc):
    y += "          - {scene: %d, a: %d, b: %d, name: %s}\n" % (c["scene"], c["a"], c["b"], c["name"])
y += """    steps:
      - uses: actions/checkout@v4
      - name: Blender 5.2.5
        uses: actions/cache@v4
        id: bl
        with: {path: /opt/blender, key: blender-5.2.5}
      - if: steps.bl.outputs.cache-hit != 'true'
        run: |
          mkdir -p /opt/blender && cd /opt/blender
          curl -sL https://download.blender.org/release/Blender5.2/blender-5.2.5-linux-x64.tar.xz | tar xJ --strip-components=1
      - name: Poly Haven assets
        uses: actions/cache@v4
        id: ph
        with: {path: cartoon-kit/rick-match/assets, key: polyhaven-kit-v1}
      - run: |
          for i in 1 2 3; do sudo apt-get update -qq && sudo apt-get install -y -qq ffmpeg libxi6 libxkbcommon0 libsm6 libgl1 libxrender1 libxfixes3 python3-numpy python3-pil python3-scipy python3-opencv >/dev/null && break; sleep 15; done
          /usr/bin/python3 -c "import numpy,PIL,scipy,cv2; print('py ok')"; ls cartoon-kit/rick-match/stories/02-potato/rig/parts | head -3
      - if: steps.ph.outputs.cache-hit != 'true'
        run: python3 -I cartoon-kit/.claude/skills/rick-style-short/scripts/polyhaven.py kit --assets $PWD/cartoon-kit/rick-match/assets --yes | tail -2
      - name: Render frames
        working-directory: cartoon-kit/rick-match/stories/02-potato
        run: |
          mkdir -p dbg/out
          export FACE_PY=$(command -v python3); echo FACE_PY=$FACE_PY
          set +e
          /opt/blender/blender -b -y --factory-startup -P potato.py -- --scene ${{ matrix.scene }} --pct 100 --samples 8 --frames ${{ matrix.a }}-${{ matrix.b }} --cpu --out $PWD/dbg/out > /tmp/render.log 2>&1
          rc=$?; n=$(ls dbg/out | wc -l)
          echo "blender rc=$rc frames=$n"
          if [ "$rc" != "0" ] || [ "$n" = "0" ]; then
            MSG=$(grep -v -E "INFO|WARNING" /tmp/render.log | tail -25 | cut -c1-220 | sed ':a;N;$!ba;s/\\n/%0A/g')
            echo "::error title=render failed rc=$rc frames=$n::$MSG"; exit 1
          fi
      - name: Encode chunk
        working-directory: cartoon-kit/rick-match/stories/02-potato/dbg/out
        run: ffmpeg -loglevel error -framerate 24 -start_number ${{ matrix.a }} -i f%04d.png -frames:v $(( ${{ matrix.b }} - ${{ matrix.a }} + 1 )) -c:v libx264 -crf 10 -preset slow -pix_fmt yuv420p ../../../../../../${{ matrix.name }}.mp4
      - uses: actions/upload-artifact@v4
        with: {name: "${{ matrix.name }}", path: "${{ matrix.name }}.mp4", retention-days: 5}
  assemble:
    needs: render
    if: always()
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - uses: actions/download-artifact@v4
        with: {path: chunks}
      - run: |
          sudo apt-get update -qq && sudo apt-get install -y -qq ffmpeg fonts-dejavu-core >/dev/null
          python3 tools/assemble.py
      - name: Publish result to branch render-output
        run: |
          git config user.name "render-bot"; git config user.email "render-bot@users.noreply.github.com"
          git checkout --orphan render-output && git rm -rf -q . && mkdir -p final && cp /tmp/final/* final/ && git add final
          git commit -q -m "potato short render" && git push -f origin render-output
"""
open(".github/workflows/render.yml", "w").write(y); print(len(inc), "chunks")

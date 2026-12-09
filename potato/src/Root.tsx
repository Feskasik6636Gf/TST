import React from "react";
import { Composition } from "remotion";
import { Smoke } from "./scenes/Smoke";
import { LabTest } from "./film/LabTest";
import { HamburgTest } from "./film/HamburgTest";
import { MicroTest } from "./film/MicroTest";
import { AerialTest } from "./film/AerialTest";
import { CityH, CityB } from "./film/CityTest";
import { ModelSheet } from "./film/ModelSheet";
import { CharPNG, CHAR_TABLE } from "./film/CharPNG";
import { CharSeq, SEQ_W, SEQ_H } from "./film/CharSeq";
import { TexSeq, TEX } from "./film/TexSeq";
import { FinalCut, FINAL_FRAMES, FinalCut6, FINAL6_FRAMES } from "./film/FinalCut";
import { TRACKS } from "./film/tracks";
import { Film, FPS, DUR } from "./film/Film";
import { PotatoFilm, PFRAMES } from "./film/Potato";
export const Root: React.FC = () => (
  <>
    <Composition id="Smoke" component={Smoke} durationInFrames={30} fps={30} width={1080} height={1920} />
    {[0, 1, 2, 3].map((m) => <Composition key={m} id={`Micro${m}`} component={MicroTest} defaultProps={{ mode: m }} durationInFrames={90} fps={30} width={1080} height={1920} />)}
    <Composition id="PotatoFilm" component={PotatoFilm} durationInFrames={PFRAMES} fps={30} width={1080} height={1920} />
    <Composition id="Film" component={Film} durationInFrames={Math.round(DUR * FPS)} fps={FPS} width={1080} height={1920} />
    <Composition id="FinalCut" component={FinalCut} durationInFrames={FINAL_FRAMES} fps={30} width={1080} height={1920} />
    <Composition id="FinalCut6" component={FinalCut6} durationInFrames={FINAL6_FRAMES} fps={30} width={1080} height={1920} />
    <Composition id="TexSeq" component={TexSeq as any} durationInFrames={1} fps={30} width={320} height={260} defaultProps={{ kind: "year" }} calculateMetadata={async ({ props }: any) => ({ durationInFrames: TEX[props.kind].frames, width: TEX[props.kind].w, height: TEX[props.kind].h })} />
    <Composition id="CharSeq" component={CharSeq as any} durationInFrames={132} fps={30} width={SEQ_W} height={SEQ_H} defaultProps={{ track: "hook_pett" }} calculateMetadata={async ({ props }: any) => ({ durationInFrames: TRACKS[props.track]?.frames ?? 132, width: Math.round((940 + 2 * (TRACKS[props.track]?.wide ?? 0)) * (props.scale ?? 1.5)), height: Math.round(1440 * (props.scale ?? 1.5)) })} />
    <Composition id="CharPNG" component={CharPNG} durationInFrames={CHAR_TABLE.length} fps={30} width={1400} height={2560} />
    <Composition id="ModelSheet" component={ModelSheet} durationInFrames={130} fps={30} width={1080} height={1920} />
    <Composition id="CityH" component={CityH} durationInFrames={40} fps={30} width={1080} height={1920} />
    <Composition id="CityB" component={CityB} durationInFrames={40} fps={30} width={1080} height={1920} />
    <Composition id="AerialTest" component={AerialTest} durationInFrames={90} fps={30} width={1080} height={1920} />
    <Composition id="HamburgTest" component={HamburgTest} durationInFrames={105} fps={30} width={1080} height={1920} />
    <Composition id="LabTest" component={LabTest} durationInFrames={90} fps={30} width={1080} height={1920} />
  </>
);

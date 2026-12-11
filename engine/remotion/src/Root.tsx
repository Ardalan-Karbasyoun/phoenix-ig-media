import React from 'react';
import {Composition, staticFile} from 'remotion';
import {Reel} from './Reel';
import tl from '../public/timeline.json';
export const RemotionRoot: React.FC = () => (
  <Composition id="Reel" component={Reel} durationInFrames={Math.ceil(tl.dur * 30)} fps={30} width={1080} height={1920} />
);

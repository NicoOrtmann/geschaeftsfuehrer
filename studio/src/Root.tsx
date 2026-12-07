import React from 'react';
import {Composition} from 'remotion';
import {Echoes, EchoesProps} from './Echoes';

const standard: EchoesProps = {audio: '', musik: null, dauer: 5, woerter: [], beats: [], hook: '', jahr: null, ort: '', fall: '', cta: null, sfx: []};

export const Root: React.FC = () => (
  <Composition id="Echoes" component={Echoes} width={1080} height={1920} fps={30} durationInFrames={150} defaultProps={standard}
    calculateMetadata={({props}) => ({durationInFrames: Math.max(30, Math.ceil(props.dauer * 30))})} />
);

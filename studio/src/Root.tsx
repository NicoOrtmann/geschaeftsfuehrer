import React from 'react';
import {Composition} from 'remotion';
import {Echoes, EchoesProps} from './Echoes';
import {Echoes2, Echoes2Props} from './Echoes2';
import {TryTricks, TryProps} from './TryTricks';
import {TryStudio, StudioProps} from './TryStudio';

const standard: EchoesProps = {audio: '', musik: null, dauer: 5, woerter: [], beats: [], hook: '', jahr: null, ort: '', fall: '', cta: null, sfx: []};

const standard2: Echoes2Props = {audio: '', musik: null, dauer: 5, woerter: [], beats: [], sfx: [], shakes: []};

const standard3: TryProps = {audio: '', musik: null, dauer: 5, woerter: [], beats: [], hook: [], aufgabe: '', promptSchlecht: '', promptGut: '', antwortSchlecht: '', antwortGut: '', trick: '', cta: null, sfx: [], shakes: []};

const standard4: StudioProps = {audio: '', musik: null, dauer: 5, woerter: [], szenen: [], sfx: [], cta: null};

export const Root: React.FC = () => (
  <>
  <Composition id="Echoes" component={Echoes} width={1080} height={1920} fps={30} durationInFrames={150} defaultProps={standard}
    calculateMetadata={({props}) => ({durationInFrames: Math.max(30, Math.ceil(props.dauer * 30))})} />

    <Composition id="Echoes2" component={Echoes2} width={1080} height={1920} fps={30} durationInFrames={150} defaultProps={standard2}
      calculateMetadata={({props}) => ({durationInFrames: Math.max(30, Math.ceil(props.dauer * 30))})} />
    <Composition id="TryTricks" component={TryTricks} width={1080} height={1920} fps={30} durationInFrames={150} defaultProps={standard3}
      calculateMetadata={({props}) => ({durationInFrames: Math.max(30, Math.ceil(props.dauer * 30))})} />
    <Composition id="TryStudio" component={TryStudio} width={1080} height={1920} fps={30} durationInFrames={150} defaultProps={standard4}
      calculateMetadata={({props}) => ({durationInFrames: Math.max(30, Math.ceil(props.dauer * 30))})} />
  </>
);

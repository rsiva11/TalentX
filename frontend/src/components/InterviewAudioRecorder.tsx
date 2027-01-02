import {useEffect,useState} from 'react';
import {useMicrophone} from '../hooks/useMicrophone';
export default function InterviewAudioRecorder({file,onFile,disabled,onRecordingChange}:{file:File|null;onFile:(v:File|null)=>void;disabled:boolean;onRecordingChange:(v:boolean)=>void}){
 const mic=useMicrophone(onFile),[url,setUrl]=useState('');
 const active=mic.state!=='idle';
 useEffect(()=>{onRecordingChange(active);return()=>onRecordingChange(false)},[active,onRecordingChange]);
 useEffect(()=>{if(!file){setUrl('');return}const u=URL.createObjectURL(file);setUrl(u);return()=>URL.revokeObjectURL(u)},[file]);
 return <div className="portal-card profile-form"><h3>Record your answer</h3><p>Recording stops after two minutes. Review the audio before sending it for transcription.</p>
 {mic.state==='idle'?<button type="button" disabled={disabled} onClick={()=>void mic.start()}>Start microphone</button>:<><p role="status">{mic.state==='requesting'?'Waiting for microphone permission…':mic.state==='recording'?'Recording…':'Finishing recording…'}</p><button type="button" disabled={mic.state!=='recording'} onClick={mic.stop}>Stop recording</button><button type="button" className="secondary" onClick={mic.cancel}>Discard recording</button></>}
 {mic.error&&<p className="error" role="alert">{mic.error}</p>}<label>Or upload audio (WAV, MP3, M4A, OGG, FLAC, WebM)<input type="file" accept=".wav,.mp3,.m4a,.ogg,.flac,.webm" disabled={disabled||active} onChange={e=>{onFile(e.target.files?.[0]||null);e.target.value=''}}/></label>
 {file&&<><p>{file.name} · {(file.size/1024).toFixed(0)} KB</p>{url&&<audio controls src={url}/>}<button type="button" className="secondary" disabled={disabled||active} onClick={()=>onFile(null)}>Remove audio</button></>}</div>
}

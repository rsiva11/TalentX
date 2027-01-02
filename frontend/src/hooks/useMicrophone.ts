import {useEffect,useRef,useState} from 'react';
const MAX_BYTES=15*1024*1024;
export function useMicrophone(onFile:(file:File)=>void){
 const [state,setState]=useState<'idle'|'requesting'|'recording'|'stopping'>('idle'),[error,setError]=useState('');
 const stream=useRef<MediaStream|null>(null),recorder=useRef<MediaRecorder|null>(null),timer=useRef<number|undefined>(undefined),generation=useRef(0),callback=useRef(onFile);
 callback.current=onFile;
 function release(){window.clearTimeout(timer.current);timer.current=undefined;stream.current?.getTracks().forEach(t=>t.stop());stream.current=null;recorder.current=null}
 function cancel(){generation.current++;const r=recorder.current;if(r&&r.state!=='inactive'){r.onstop=null;r.ondataavailable=null;r.onerror=null;r.stop()}release();setState('idle')}
 useEffect(()=>()=>{generation.current++;const r=recorder.current;if(r&&r.state!=='inactive'){r.onstop=null;r.ondataavailable=null;r.onerror=null;r.stop()}release()},[]);
 function stop(){if(recorder.current?.state==='recording'){setState('stopping');recorder.current.stop()}}
 async function start(){
  if(state!=='idle'||stream.current)return;setError('');
  if(!navigator.mediaDevices?.getUserMedia||typeof MediaRecorder==='undefined'){setError('Microphone recording requires a supported browser on HTTPS or localhost. You can upload audio instead.');return}
  const formats=[['audio/webm;codecs=opus','webm'],['audio/ogg;codecs=opus','ogg'],['audio/mp4','m4a']];
  const format=formats.find(([mime])=>MediaRecorder.isTypeSupported(mime));
  if(!format){setError('No supported recording format. Upload an audio file instead.');return}
  const request=++generation.current;setState('requesting');
  try{
   const media=await navigator.mediaDevices.getUserMedia({audio:true,video:false});
   if(request!==generation.current){media.getTracks().forEach(t=>t.stop());return}
   stream.current=media;
   const r=new MediaRecorder(media,{mimeType:format[0],audioBitsPerSecond:64000});recorder.current=r;
   const chunks:Blob[]=[];let size=0;let exceeded=false;
   r.ondataavailable=e=>{if(request!==generation.current)return;if(e.data.size){size+=e.data.size;if(size>MAX_BYTES){exceeded=true;stop();return}chunks.push(e.data)}};
   r.onstop=()=>{if(request!==generation.current)return;release();setState('idle');if(exceeded){setError('Recording exceeds 15 MB. Record a shorter answer.');return}const blob=new Blob(chunks,{type:r.mimeType||format[0]});if(blob.size===0){setError('No audio recorded. Try again.');return}callback.current(new File([blob],'interview-answer.'+format[1],{type:blob.type}))};
   r.onerror=()=>{if(request!==generation.current)return;cancel();setError('Recording failed. Try again or upload audio.')};
   r.start(1000);setState('recording');timer.current=window.setTimeout(stop,120000);
  }catch(e){if(request!==generation.current)return;release();setState('idle');setError(e instanceof DOMException&&e.name==='NotAllowedError'?'Microphone permission denied. Enable permission or upload audio.':'Unable to access the microphone.')}
 }
 return {state,error,start,stop,cancel};
}

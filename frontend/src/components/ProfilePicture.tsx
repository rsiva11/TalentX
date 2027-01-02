import {useEffect,useState,useRef} from 'react';
import {binary} from '../api/candidate.api';
import {uploadPicture,deletePicture} from '../api/users.api';
import {useAction} from '../hooks/useAction';
import ActionStatus from './ActionStatus';
export default function ProfilePicture({token,pictureId,onChange}:{token:string;pictureId:string|null;onChange:(v:string|null)=>void}){
 const [url,setUrl]=useState(''),[error,setError]=useState(''),[file,setFile]=useState<File|null>(null);
 const input=useRef<HTMLInputElement>(null),a=useAction();
 useEffect(()=>{let active=true;let objectUrl='';setUrl('');setError('');if(pictureId)void binary(token,'/candidates/profile/picture',['image/jpeg','image/png']).then(blob=>{if(active){objectUrl=URL.createObjectURL(blob);setUrl(objectUrl)}}).catch(e=>{if(active)setError(e instanceof Error?e.message:'Image unavailable')});return()=>{active=false;if(objectUrl)URL.revokeObjectURL(objectUrl)}},[token,pictureId]);
 return <article className="portal-card profile-form"><h2>Profile picture</h2>{url&&<img src={url} alt="Your profile picture" width={100} height={100} style={{objectFit:'cover',borderRadius:'50%'}}/>}{error&&<p role="alert">{error}</p>}<form className="profile-form" onSubmit={e=>{e.preventDefault();if(file)void a.run(async()=>{if(!['image/jpeg','image/png'].includes(file.type)||file.size===0||file.size>2*1024*1024)throw new Error('Choose a JPEG or PNG image up to 2 MB.');const p=await uploadPicture(token,file);onChange(p.profile_picture_id||null);setFile(null);if(input.current)input.current.value='';a.setNotice('Profile picture updated.')})}}><label>JPEG or PNG, up to 2 MB<input ref={input} type="file" accept="image/jpeg,image/png" required disabled={a.busy} onChange={e=>setFile(e.target.files?.[0]||null)}/></label><button disabled={a.busy||!file}>Upload picture</button></form>{pictureId&&<button className="secondary" disabled={a.busy} onClick={()=>{if(window.confirm('Remove your profile picture?'))void a.run(async()=>{await deletePicture(token);onChange(null);a.setNotice('Picture removed.')})}}>Remove picture</button>}<ActionStatus {...a}/></article>
}

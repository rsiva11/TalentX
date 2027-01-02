import {useRef,useState} from 'react';
export function useAction(){const lock=useRef(false);const [busy,setBusy]=useState(false),[error,setError]=useState(''),[notice,setNotice]=useState('');
 async function run(action:()=>Promise<void>){if(lock.current)return;lock.current=true;setBusy(true);setError('');setNotice('');try{await action()}catch(e){setError(e instanceof Error?e.message:'Request failed.')}finally{lock.current=false;setBusy(false)}}
 return {busy,error,notice,setNotice,run};
}

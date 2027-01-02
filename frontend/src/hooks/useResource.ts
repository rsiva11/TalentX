import {useEffect,useState} from 'react';
export function useResource<T>(load:()=>Promise<T>,revision:number){
 const [data,setData]=useState<T|null>(null),[error,setError]=useState(''),[loading,setLoading]=useState(true);
 useEffect(()=>{let active=true;setData(null);setLoading(true);setError('');load().then(v=>{if(active)setData(v)}).catch(e=>{if(active)setError(e instanceof Error?e.message:'Request failed')}).finally(()=>{if(active)setLoading(false)});return()=>{active=false}},[load,revision]);
 return {data,error,loading};
}

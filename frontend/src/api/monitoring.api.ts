import {apiRequest} from './client';
export interface RuntimeSnapshot {scope:string;started_at:string;counts:Record<string,number>;inference:Record<string,number>;recent_guardrails:{event:string;timestamp:string}[];mcp_enabled:boolean;mcp_email_enabled:boolean}
export const runtimeSnapshot=(token:string)=>apiRequest<RuntimeSnapshot>('/platform/monitoring/runtime',token);

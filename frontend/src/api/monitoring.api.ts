import {apiRequest} from './client';
export interface AgentMetric {name:string;started:number;active:number;succeeded:number;failed:number;cancelled:number;duration_seconds:number;last_finished_at:string|null}
export interface RuntimeSnapshot {agents:AgentMetric[];scope:string;started_at:string;counts:Record<string,number>;inference:Record<string,number>;recent_guardrails:{event:string;timestamp:string}[];mcp_enabled:boolean;mcp_email_enabled:boolean}
export const runtimeSnapshot=(token:string)=>apiRequest<RuntimeSnapshot>('/platform/monitoring/runtime',token);

export interface HistoricalSnapshot {worker:string;captured_at:string;runtime:Omit<RuntimeSnapshot,'agents'|'mcp_enabled'|'mcp_email_enabled'>;agents:AgentMetric[]}
export const telemetryHistory=(token:string,hours:number,offset:number)=>apiRequest<HistoricalSnapshot[]>('/platform/monitoring/history?hours='+hours+'&limit=20&offset='+offset,token);

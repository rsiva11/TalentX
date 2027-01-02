import React from 'react';
import {createRoot} from 'react-dom/client';
import App from './App';
import './styles/globals.css';
import './styles/portal.css';
import './styles/metrics.css';
const root=document.getElementById('root');
if(!root)throw new Error('Missing React root element');
createRoot(root).render(<React.StrictMode><App/></React.StrictMode>);

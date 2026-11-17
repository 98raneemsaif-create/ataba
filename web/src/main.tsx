import React from 'react';
import ReactDOM from 'react-dom/client';
import { BrowserRouter, Route, Routes } from 'react-router-dom';
import { DemoProvider } from './state';
import { Dashboard, NotFound, Welcome } from './screens';
import './styles.css';
ReactDOM.createRoot(document.getElementById('root')!).render(<React.StrictMode><BrowserRouter><DemoProvider><Routes><Route path="/" element={<Welcome/>}/><Route path="/demo/overview" element={<Dashboard/>}/><Route path="*" element={<NotFound/>}/></Routes></DemoProvider></BrowserRouter></React.StrictMode>);

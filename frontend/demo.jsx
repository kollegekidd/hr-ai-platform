import React from 'react';
import { createRoot } from 'react-dom/client';
import { HashRouter, Routes, Route } from 'react-router-dom';
import Candidates from './src/pages/Candidates';
import Detail from './src/pages/CandidateDetail';
import './src/styles/index.css';
createRoot(document.getElementById('root')).render(<HashRouter><main style={{maxWidth:1180,margin:'auto',padding:'2vw'}}>
<p style={{color:'#475569'}}>Локальная проверка · Вымышленные данные</p>
<Routes><Route path="/candidates/:id" element={<Detail/>}/><Route path="*" element={<Candidates/>}/></Routes></main></HashRouter>);

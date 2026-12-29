'use strict';
const statusLine=document.getElementById('log');
try{
  statusLine.textContent='Loading…';
  require('./engine.js');
  statusLine.textContent='Director 4 • V1/V2 + A1/A2';
}catch(e){statusLine.textContent=String(e)+' '+e.stack;}

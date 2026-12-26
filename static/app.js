let me=null;const $=id=>document.getElementById(id);const esc=s=>String(s??'').replace(/[&<>"]/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c]));
async function api(p,o={}){const r=await fetch(p,{headers:{'Content-Type':'application/json'},...o});const d=await r.json().catch(()=>({}));if(!r.ok)throw new Error(d.error||'Error');return d}
function authUI(){const path=location.pathname;$('who').innerHTML=me?esc(me.name)+' ('+esc(me.role)+') <button onclick="signout()">Sign out</button>':'';
 if(me){$('auth').innerHTML='<h2>Welcome, '+esc(me.name)+'</h2><p>You are already signed in.</p>';return}
 const mode=path=='/signup'?'signup':path=='/forgot'?'forgot':'signin';
 $('auth').innerHTML=`<h2>${mode=='signup'?'Create account':mode=='forgot'?'Forgot password':'Sign in'}</h2>
 ${mode=='signup'?'<label>Name<input id="aname"></label>':''}<label>Email<input id="aemail" type="email"></label>
 ${mode!='forgot'?'<label>Password<input id="apass" type="password"></label>':''}
 ${mode=='forgot'?'<label>Reset code (after requesting)<input id="acode"></label><label>New password<input id="apass" type="password"></label>':''}
 <button class="primary" onclick="auth('${mode}')">${mode=='signup'?'Sign up':mode=='forgot'?'Request / reset':'Sign in'}</button>
 <p><a href="/signin">Sign in</a> · <a href="/signup">Sign up</a> · <a href="/forgot">Forgot password</a></p><p id="amsg"></p>`}
async function auth(mode){try{let d;
 if(mode=='signup')d=await api('/api/signup',{method:'POST',body:JSON.stringify({name:$('aname').value,email:$('aemail').value,password:$('apass').value})});
 else if(mode=='signin'){if(!$('aemail').value||!$('apass').value)throw new Error('Email and password are required.');d=await api('/api/signin',{method:'POST',body:JSON.stringify({email:$('aemail').value,password:$('apass').value})})}
 else{if(!$('aemail').value)throw new Error('Please enter your registered email.');d=$('acode').value?await api('/api/reset',{method:'POST',body:JSON.stringify({email:$('aemail').value,code:$('acode').value,password:$('apass').value})}):await api('/api/forgot',{method:'POST',body:JSON.stringify({email:$('aemail').value})})}
 if(mode=='forgot'&&!$('acode').value){$('amsg').textContent=d.message+' Enter the code and new password above, then press Request / reset again.';$('acode').focus();return}alert(d.message);location.href='/'}catch(e){$('amsg').textContent=e.message}}
async function signout(){await api('/api/signout',{method:'POST',body:'{}'});location.href='/'}
function payload(){return{employee:$('employee').value,kind:$('kind').value,dept:$('dept').value,role:$('role').value,start:$('start').value,access:$('access').value}}
async function preview(){const r=await api('/api/recommend',{method:'POST',body:JSON.stringify(payload())});
 $('rec').innerHTML=`<h3 class="${r.risk_level.toLowerCase()}">${r.risk_level} risk ${r.risk}/100</h3><p>${esc(r.explanation)}</p><p>${r.access.map(a=>'<span class="pill">'+esc(a)+'</span>').join('')}</p><p>Approvals: ${r.approvals.map(esc).join(', ')}</p>`}
async function createReq(){try{const d=await api('/api/requests',{method:'POST',body:JSON.stringify(payload())});alert(d.message);loadAll()}catch(e){alert(e.message)}}
async function act(id,a){try{await api(`/api/requests/${id}/${a}`,{method:'POST',body:'{}'});loadAll()}catch(e){alert(e.message)}}
async function loadAll(){const s=await api('/api/stats');$('stats').innerHTML=[['Requests',s.requests],['Pending',s.pending],['Completed',s.completed],['High risk open',s.high_risk],['Users',s.users]].map(x=>`<div class="stat"><b>${x[1]}</b>${x[0]}</div>`).join('');
 try{const a=await api('/api/audit');$('auditList').innerHTML=a.audit.map(x=>`<p>${new Date(x.created*1000).toLocaleString('en-GB')} — <b>${esc(x.action)}</b> ${esc(x.detail)} by ${esc(x.actor)}</p>`).join('')||'No audit entries yet.'}catch(e){$('auditList').textContent=e.message}
 if(!me){$('requests').innerHTML='Sign in to create and view requests.';$('notes').innerHTML='Sign in for notifications.';return}
 const d=await api('/api/requests');$('requests').innerHTML=d.requests.map(r=>`<div class="req"><h3>#${r.id} ${esc(r.employee)} — ${esc(r.kind)} · ${esc(r.dept)} · ${esc(r.role)}</h3><p>Status: <b>${esc(r.status)}</b> · <span class="${r.risk_level.toLowerCase()}">${r.risk_level} risk ${r.risk}/100</span></p><p>${r.access.map(x=>'<span class="pill">'+esc(x)+'</span>').join('')}</p><details><summary>Provisioning checklist</summary><ol>${r.tasks.map(t=>'<li>'+esc(t)+'</li>').join('')}</ol></details>${me.role!='user'&&r.status=='Pending approval'?`<button onclick="act(${r.id},'approve')">Approve</button><button onclick="act(${r.id},'reject')">Reject</button>`:me.role!='user'&&r.status=='Approved — provisioning'?`<button onclick="act(${r.id},'complete')">Complete</button><button onclick="act(${r.id},'reject')">Reject</button>`:''}</div>`).join('')||'No requests yet.';
 const n=await api('/api/notes');$('notes').innerHTML=n.notes.map(x=>`<p><b>${esc(x.title)}</b> — ${esc(x.body)}</p>`).join('')||'No notifications yet.'}
(async()=>{me=(await api('/api/me')).user;authUI();loadAll();setInterval(loadAll,15000)})();

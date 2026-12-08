import React, { useEffect, useId, useMemo, useRef, useState } from 'react';
import { createRoot } from 'react-dom/client';
import { Activity, ArrowUpRight, BriefcaseBusiness, Check, ChevronRight, CircleHelp, Command, FileText, Filter, LayoutDashboard, Menu, MessageSquareText, Plus, Search, Send, Settings2, ShieldCheck, Sparkles, Upload, Users, X, Clock3, CheckCircle2, LoaderCircle, Pencil, Trash2 } from 'lucide-react';
import './style.css';

const stages = ['Applied','Screening','Interview','Offer','Hired','Rejected'];
const readCsrf = () => document.cookie.split('; ').find(cookie=>cookie.startsWith('csrftoken='))?.split('=')[1];

const api = async (path, opts={}) => {
  const headers = { ...(opts.headers||{}) };
  if (opts.body && !(opts.body instanceof FormData)) headers['Content-Type']='application/json';
  if (opts.method && !['GET', 'HEAD', 'OPTIONS'].includes(opts.method)) {
    if (!readCsrf()) await fetch('/api/metrics/', { credentials: 'same-origin' });
    const csrf = readCsrf();
    if (!csrf) throw new Error('The workspace could not initialize this request. Reload and try again.');
    headers['X-CSRFToken'] = csrf;
  }
  const res = await fetch(`/api/${path}`, {credentials:'include', ...opts, headers});
  const data = await res.json().catch(()=>({}));
  if (!res.ok) {
    const fields = Object.entries(data).filter(([, value]) => Array.isArray(value));
    throw new Error(data.error || data.detail || fields.map(([key, value]) => `${key.replaceAll('_', ' ')} — ${value.join(' ')}`).join(' ') || 'Something went wrong');
  }
  return data;
};
const initials = name => (name||'?').split(' ').map(x=>x[0]).join('').slice(0,2).toUpperCase();
const colors = ['violet','blue','mint','orange','pink'];
function App(){
 const [page,setPage]=useState('Overview'),[metrics,setMetrics]=useState(null),[candidates,setCandidates]=useState([]),[jobs,setJobs]=useState([]),[docs,setDocs]=useState([]),[search,setSearch]=useState(''),[filter,setFilter]=useState('All'),[notice,setNotice]=useState(''),[modal,setModal]=useState(''),[editCandidate,setEditCandidate]=useState(null),[editJob,setEditJob]=useState(null),[mobile,setMobile]=useState(false);
 const [scrollTarget, setScrollTarget] = useState('');
 const refresh=async()=>{try{const [m,c,j,d]=await Promise.all([api('metrics/'),api('candidates/'),api('jobs/'),api('documents/')]);setMetrics(m);setCandidates(c);setJobs(j);setDocs(d)}catch(e){setNotice(e.message)}};
 useEffect(()=>{refresh()},[]);
 useEffect(() => {
   const openSearch = event => {
     if ((event.ctrlKey || event.metaKey) && event.key.toLowerCase() === 'k') {
       event.preventDefault();
       setMobile(false);
       setModal('search');
     }
   };
   window.addEventListener('keydown', openSearch);
   return () => window.removeEventListener('keydown', openSearch);
 }, []);
 useEffect(() => {
   if (!scrollTarget) return;
   const target = document.getElementById(scrollTarget);
   target?.focus({ preventScroll: true });
   target?.scrollIntoView({ block: 'nearest' });
   setScrollTarget('');
 }, [page, scrollTarget]);
 const filtered=useMemo(()=>candidates.filter(c=>(filter==='All'||c.stage===filter)&&(!search||`${c.name} ${c.role} ${c.email}`.toLowerCase().includes(search.toLowerCase()))),[candidates,filter,search]);
 const flash=(msg)=>{setNotice(msg);setTimeout(()=>setNotice(''),3600)};
 const nav=[['Overview',LayoutDashboard],['Candidates',Users],['Jobs',BriefcaseBusiness],['AI assistant',MessageSquareText]];
 const closeModal = () => setModal('');
 const openModal = name => { setMobile(false); setModal(name); };
 const navigate = name => { setMobile(false); setPage(name); };
 const selectResult = result => {
   closeModal();
   if (result.type === 'candidate') {
     setSearch('');
     setFilter('All');
     navigate('Candidates');
   } else {
     navigate('Jobs');
   }
   setScrollTarget(result.target);
 };
 return <div className="app-shell">
  <aside className={`sidebar ${mobile?'open':''}`}><div className="brand"><div className="brand-mark"><Command size={19}/></div><span>talent<span className="brand-light">desk</span></span><button className="icon-btn mobile-close" aria-label="Close navigation" onClick={()=>setMobile(false)}><X size={18}/></button></div>
   <div className="workspace"><div className="workspace-logo">D</div><div><b>Defitex hiring</b><small>Workspace</small></div></div>
   <p className="nav-label">WORKSPACE</p><nav>{nav.map(([name,Icon])=><button key={name} className={`nav-item ${page===name?'active':''}`} onClick={()=>navigate(name)}><Icon size={17}/><span>{name}</span>{name==='AI assistant'&&<span className="new-tag">AI</span>}</button>)}</nav>
   <p className="nav-label second-label">MANAGE</p><nav><button className="nav-item" onClick={()=>openModal('import')}><Upload size={17}/><span>Import candidates</span></button><button className="nav-item" onClick={()=>{ navigate('Jobs'); setScrollTarget('policy-documents'); }}><FileText size={17}/><span>Policy documents</span><span className="nav-count">{docs.length}</span></button></nav>
   <div className="sidebar-bottom"><button className="help-card" onClick={()=>openModal('guide')}><span className="help-icon"><CircleHelp size={17}/></span><span className="help-copy"><b>Need a hand?</b><span>Open quick guide</span></span><ChevronRight size={15}/></button></div>
  </aside><main className="main-area"><header className="topbar"><div className="top-left"><button className="icon-btn hamburger" aria-label="Open navigation" onClick={()=>setMobile(true)}><Menu size={19}/></button><div className="crumb">Workspace <ChevronRight size={14}/> <b>{page}</b></div></div><div className="top-actions"><button className="search-global" aria-label="Search workspace" onClick={()=>openModal('search')}><Search size={16}/><span>Search workspace</span><kbd>Ctrl/⌘ K</kbd></button><button className="icon-btn" title="Notifications" onClick={()=>openModal('notifications')}><Activity size={17}/></button></div></header>
  <section className="content">
   {page==='Overview'&&<Dashboard metrics={metrics} setPage={navigate} setModal={openModal} />}
   {page==='Candidates'&&<Candidates candidates={filtered} total={candidates.length} search={search} setSearch={setSearch} filter={filter} setFilter={setFilter} onRefresh={refresh} flash={flash} setModal={setModal} editCandidate={c=>{setEditCandidate(c);setModal('edit-candidate')}} />}
   {page==='Jobs'&&<Jobs jobs={jobs} docs={docs} onRefresh={refresh} flash={flash} setModal={setModal} editJob={j=>{setEditJob(j);setModal('edit-job')}} />}
   {page==='AI assistant'&&<Assistant refresh={refresh} flash={flash} />}
  </section></main>
  {notice&&<div className="toast"><CheckCircle2 size={17}/>{notice}</div>}
  {modal==='import'&&<ImportModal close={closeModal} done={closeModal} onImported={refresh} flash={flash}/>}
  {(modal==='candidate'||modal==='edit-candidate')&&<CandidateModal jobs={jobs} close={()=>setModal('')} done={()=>{setModal('');refresh()}} candidate={modal==='edit-candidate'?editCandidate:null} flash={flash}/>}
  {(modal==='job'||modal==='edit-job')&&<JobModal close={()=>setModal('')} done={()=>{setModal('');refresh()}} flash={flash} job={modal==='edit-job'?editJob:null}/>}
  {modal==='search'&&<WorkspaceSearch candidates={candidates} jobs={jobs} docs={docs} close={closeModal} selectResult={selectResult}/>}
  {modal==='notifications'&&<Modal title="Notifications" description="Recent additions to your talent pool." close={closeModal}>
    <div className="workspace-results">
      {metrics?.recent?.length ? metrics.recent.map(candidate => (
        <button key={candidate.id} className="workspace-result" onClick={()=>selectResult({ type: 'candidate', target: `candidate-${candidate.id}` })}>
          <Users size={16}/><span><b>{candidate.name}</b><small>{candidate.stage} · {new Date(candidate.created_at).toLocaleDateString()}</small></span><ChevronRight size={14}/>
        </button>
      )) : <p>{metrics ? 'No candidate activity yet.' : 'Candidate activity is unavailable.'}</p>}
    </div>
  </Modal>}
  {modal==='guide'&&<Modal title="Quick guide" description="Start with a job, add candidates, and review changes." close={closeModal}>
    <ul className="workspace-guide">
      <li>Create a job, then add candidates and assign them to the opening.</li>
      <li>Import a CSV with names and emails. TalentDesk normalizes fields and updates records by email.</li>
      <li>Upload a text-based PDF or TXT policy from Jobs & policies to give the assistant another source.</li>
      <li>Ask the assistant for a stage change, then select Approve or Decline on the proposal.</li>
    </ul>
    <div className="modal-actions"><button className="btn primary" onClick={closeModal}>Done</button></div>
  </Modal>}
 </div>
}
function PageTitle({eyebrow,title,description,children}){return <div className="page-heading"><div><div className="eyebrow">{eyebrow}</div><h1>{title}</h1><p>{description}</p></div><div className="heading-actions">{children}</div></div>}
function Dashboard({metrics:m,setPage,setModal}){
 const today = new Intl.DateTimeFormat('en-IN', { dateStyle: 'full' }).format(new Date());
 const cards = [['Total candidates',m?.candidates,Users,'violet'],['Open positions',m?.open_jobs,BriefcaseBusiness,'blue'],['At interview',m?.interviews,MessageSquareText,'orange'],['At offer',m?.offers,CheckCircle2,'mint']];
 return <><PageTitle eyebrow={today} title="Hiring overview" description="Here’s what’s happening across your hiring pipeline today."><button className="btn secondary" onClick={()=>setModal('import')}><Upload size={15}/> Import CSV</button><button className="btn primary" onClick={()=>setModal('candidate')}><Plus size={16}/> Add candidate</button></PageTitle>
 <div className="metric-grid">{cards.map(([label,val,Icon,color])=><div className="metric-card" key={label}><div className="metric-top"><span>{label}</span><div className={`metric-icon ${color}`}><Icon size={17}/></div></div><div className="metric-value">{val ?? "—"}</div></div>)}</div>
 <div className="dashboard-grid"><section className="panel pipeline-panel"><div className="panel-head"><div><h2>Hiring pipeline</h2><p>Candidate distribution by stage</p></div><button className="text-button" onClick={()=>setPage('Candidates')}>View candidates <ChevronRight size={14}/></button></div><div className="pipeline-list">{stages.map((stage,i)=>{const n=m?.stage_counts?.[stage]||0;const total=Math.max(1,m?.candidates||0);return <div className="pipeline-row" key={stage}><div className="pipeline-name"><span className={`stage-dot ${stage.toLowerCase()}`}/>{stage}<span className="pipeline-num">{n}</span></div><div className="progress-track"><div className={`progress-fill p${i}`} style={{width:`${n/total*100}%`}}/></div><small>{Math.round(n/total*100)}%</small></div>})}</div></section>
 <section className="panel quick-panel"><div className="panel-head"><div><h2>Quick actions</h2><p>Keep your workflow moving</p></div></div><button className="quick-action" onClick={()=>setModal('candidate')}><span className="quick-icon violet"><Plus size={17}/></span><span><b>Add a candidate</b><small>Create a candidate profile</small></span><ChevronRight size={16}/></button><button className="quick-action" onClick={()=>setModal('import')}><span className="quick-icon blue"><Upload size={17}/></span><span><b>Import from CSV</b><small>Clean up your candidate list</small></span><ChevronRight size={16}/></button><button className="quick-action" onClick={()=>setPage('AI assistant')}><span className="quick-icon mint"><Sparkles size={17}/></span><span><b>Ask your AI assistant</b><small>Find answers from your data</small></span><ChevronRight size={16}/></button></section></div>
 <section className="panel recent-panel"><div className="panel-head"><div><h2>Recent candidates</h2><p>Latest additions to your talent pool</p></div><button className="text-button" onClick={()=>setPage('Candidates')}>View all <ChevronRight size={14}/></button></div><div className="table-wrap"><table><thead><tr><th>CANDIDATE</th><th>ROLE</th><th>STAGE</th><th>NOTICE PERIOD</th><th>ADDED</th><th></th></tr></thead><tbody>{(m?.recent||[]).map(c=><CandidateRow key={c.id} c={c}/>)}</tbody></table>{!m?.recent?.length&&<Empty text="No candidates yet. Add one or import a CSV to get started."/>}</div></section></>;
}
function CandidateRow({c,onStage,onEdit,onDelete}){return <tr id={`candidate-${c.id}`} tabIndex={-1}><td><div className="person-cell"><div className={`avatar avatar-${colors[c.id%colors.length]}`}>{initials(c.name)}</div><div><b>{c.name}</b><small>{c.email}</small></div></div></td><td>{c.role||c.job_title||<span className="muted">Unassigned</span>}</td><td>{onStage?<select className={`stage-select ${c.stage.toLowerCase()}`} aria-label={`Stage for ${c.name}`} value={c.stage} onChange={e=>onStage(c,e.target.value)}>{stages.map(x=><option key={x}>{x}</option>)}</select>:<span className={`badge ${c.stage.toLowerCase()}`}><i/>{c.stage}</span>}</td><td>{c.notice_period_days==null?<span className="muted">—</span>:<span className="notice"><Clock3 size={13}/>{c.notice_period_days} days</span>}</td><td>{new Date(c.created_at).toLocaleDateString('en-IN',{day:'2-digit',month:'short'})}</td><td>{onEdit?<div className="row-actions"><button className="row-action" onClick={()=>onEdit(c)} title="Edit candidate"><Settings2 size={14}/></button><button className="row-action delete" onClick={()=>onDelete(c)} title="Delete candidate"><X size={14}/></button></div>:null}</td></tr>}
function Empty({text}){return <div className="empty-state"><Users size={22}/><span>{text}</span></div>}
function Candidates({candidates,total,search,setSearch,filter,setFilter,onRefresh,flash,setModal,editCandidate}){const stageUpdate=async(c,stage)=>{try{await api(`candidates/${c.id}/`,{method:'PATCH',body:JSON.stringify({stage})});flash(`${c.name} moved to ${stage}.`);onRefresh()}catch(e){flash(e.message)}};const remove=async c=>{if(!window.confirm(`Delete ${c.name} from candidates?`))return;try{await api(`candidates/${c.id}/`,{method:'DELETE'});flash('Candidate deleted.');onRefresh()}catch(e){flash(e.message)}};return <><PageTitle eyebrow="TALENT POOL" title="Candidates" description={`${total} people in your talent pool. Track every conversation from first application to offer.`}><button className="btn secondary" onClick={()=>setModal('import')}><Upload size={15}/> Import CSV</button><button className="btn primary" onClick={()=>setModal('candidate')}><Plus size={16}/> Add candidate</button></PageTitle><section className="panel candidates-panel"><div className="toolbar"><div className="search-inline"><Search size={16}/><input value={search} onChange={e=>setSearch(e.target.value)} placeholder="Search candidates..."/></div><div className="filters"><Filter size={15}/><select aria-label="Filter candidates by stage" value={filter} onChange={e=>setFilter(e.target.value)}><option>All</option>{stages.map(s=><option key={s}>{s}</option>)}</select><button className="btn secondary compact" onClick={onRefresh}>Refresh</button></div></div><div className="table-wrap"><table><thead><tr><th>CANDIDATE</th><th>ROLE</th><th>STAGE</th><th>NOTICE PERIOD</th><th>ADDED</th><th></th></tr></thead><tbody>{candidates.map(c=><CandidateRow key={c.id} c={c} onStage={stageUpdate} onEdit={editCandidate} onDelete={remove}/>)}</tbody></table>{!candidates.length&&<Empty text="No candidates match this view yet."/>}</div></section></>}
function Jobs({jobs,docs,onRefresh,flash,setModal,editJob}){const file=useRef();const removeJob=async j=>{if(!window.confirm(`Delete ${j.title}? Candidates assigned to it will become unassigned.`))return;try{await api(`jobs/${j.id}/`,{method:'DELETE'});flash('Job deleted.');onRefresh()}catch(e){flash(e.message)}};const upload=async f=>{const fd=new FormData();fd.append('file',f);try{await api('documents/',{method:'POST',body:fd});flash('Policy document uploaded and indexed.');onRefresh()}catch(e){flash(e.message)}};return <><PageTitle eyebrow="HIRING WORKSPACE" title="Jobs & policies" description="Manage open roles and give your AI assistant trusted policy documents."><button className="btn primary" onClick={()=>setModal('job')}><Plus size={16}/> Create job</button></PageTitle><div className="section-subhead"><div><h2>Open roles <span className="count-pill">{jobs.length}</span></h2><p>Every opening linked to your candidates</p></div></div><div className="job-grid">{jobs.map(j=><article className="job-card" id={`job-${j.id}`} tabIndex={-1} key={j.id}><div className="job-card-top"><div className="job-icon"><BriefcaseBusiness size={18}/></div><span className={`badge ${j.status.toLowerCase()}`}><i/>{j.status}</span><button className="row-action" onClick={()=>editJob(j)} title="Edit job"><Pencil size={13}/></button><button className="row-action delete" onClick={()=>removeJob(j)} title="Delete job"><Trash2 size={13}/></button></div><h3>{j.title}</h3><p>{j.department||'General'} {j.location&&`· ${j.location}`}</p><div className="job-card-bottom"><span><Users size={14}/>{j.candidate_count||0} candidates</span><span>Created {new Date(j.created_at).toLocaleDateString('en-IN',{day:'2-digit',month:'short'})}</span></div></article>)}{!jobs.length&&<div className="panel job-empty"><BriefcaseBusiness size={26}/><h3>No job openings yet</h3><p>Create your first job to start organizing candidates.</p><button className="btn primary" onClick={()=>setModal('job')}><Plus size={15}/> Create job</button></div>}</div><div className="section-subhead policy-title" id="policy-documents" tabIndex={-1}><div><h2>Policy documents <span className="count-pill">{docs.length}</span></h2><p>Used by the assistant to answer policy questions with citations</p></div><button className="btn secondary" onClick={()=>file.current.click()}><Upload size={15}/> Upload policy</button><input ref={file} hidden type="file" accept=".pdf,.txt" onChange={e=>{const selected=e.target.files[0];e.target.value="";if(selected)upload(selected)}}/></div><div className="panel doc-list">{docs.length?docs.map(d=><div className="doc-row" id={`policy-${d.id}`} tabIndex={-1} key={d.id}><span className="doc-icon"><FileText size={17}/></span><span><b>{d.name}</b><small>Uploaded {new Date(d.uploaded_at).toLocaleDateString('en-IN')}</small></span><span className="indexed"><CheckCircle2 size={14}/> Ready for AI</span></div>):<div className="doc-empty"><FileText size={20}/><span>No policies uploaded yet. Add a PDF or TXT file to ground assistant answers.</span></div>}</div></>}
function Assistant({refresh,flash}){const [msgs,setMsgs]=useState([{role:'assistant',text:'I can answer questions using live candidate and job data, plus uploaded policy documents. Try asking who can join soon, or ask me to propose a candidate stage update.',sources:[]}]);const [input,setInput]=useState(''),[busy,setBusy]=useState(false),[pending,setPending]=useState({});const bottom=useRef();useEffect(() => { bottom.current?.scrollIntoView({ block: 'nearest' }); }, [msgs]);const ask=async(q=input)=>{if(!q.trim()||busy)return;setInput('');setMsgs(m=>[...m,{role:'user',text:q}]);setBusy(true);try{const result=await api('chat/',{method:'POST',body:JSON.stringify({message:q})});setMsgs(m=>[...m,{role:'assistant',text:result.answer,mode:result.mode,sources:result.sources||[],proposal:result.proposal}]);}catch(e){setMsgs(m=>[...m,{role:'assistant',text:e.message,sources:[]}])}finally{setBusy(false)}};const decide=async(proposal,decision)=>{const {id, confirmation_token} = proposal;setPending(p=>({...p,[id]:true}));try{const result=await api(`actions/${id}/${decision}/`,{method:'POST',body:JSON.stringify({confirmation_token})});flash(decision==='approve'?'Candidate updated.':'Proposal declined.');setMsgs(m=>m.map(x=>x.proposal?.id===id?{...x,proposal:{...x.proposal,status:result.status}}:x));refresh()}catch(e){flash(e.message)}finally{setPending(p=>({...p,[id]:false}))}};return <><PageTitle eyebrow="GROUNDed AI · LIVE HIRING DATA" title="Ask your hiring copilot" description="Answers come from your candidate records and uploaded policy documents. Changes always wait for your approval."><span className="secure-pill"><ShieldCheck size={14}/> Human approval required</span></PageTitle><div className="assistant-layout"><section className="panel chat-panel"><div className="chat-top"><div className="assistant-ident"><div className="assistant-avatar"><Sparkles size={19}/></div><div><b>TalentDesk assistant</b><small><i/> Connected to live workspace</small></div></div></div><div className="chat-messages">{msgs.map((m,i)=><div className={`message ${m.role}`} key={i}><div className={m.role==='assistant'?'assistant-mini':'user-mini'}>{m.role==='assistant'?<Sparkles size={14}/>: 'You'}</div><div className="message-body"><div className="bubble">{m.text}</div>{m.proposal&&<div className="proposal-card"><div className="proposal-head"><span className="proposal-icon"><ShieldCheck size={16}/></span><div><b>Proposed stage change</b><small>Nothing changes until approved</small></div><span className={`proposal-status ${m.proposal.status?.toLowerCase()||'pending'}`}>{m.proposal.status||'Pending'}</span></div><div className="proposal-change"><b>{m.proposal.candidate}</b><span>{m.proposal.from_stage}<ChevronRight size={14}/><strong>{m.proposal.to_stage}</strong></span></div>{m.proposal.status==='Pending'&&<div className="proposal-buttons"><button className="btn secondary compact" onClick={()=>decide(m.proposal,'reject')} disabled={pending[m.proposal.id]}>Decline</button><button className="btn primary compact" onClick={()=>decide(m.proposal,'approve')} disabled={pending[m.proposal.id]}>{pending[m.proposal.id]?<LoaderCircle className="spin" size={14}/>:<Check size={14}/>} Approve change</button></div>}</div>}{!!m.sources?.length&&<div className="sources"><span>{m.mode==='groq' ? 'Groq · Sources' : m.mode==='grounded-fallback' ? 'Local answer · Sources' : 'Sources'}</span>{m.sources.map((s,k)=><span className="source-chip" key={k}><FileText size={12}/>{s.label}</span>)}</div>}</div></div>)}{busy&&<div className="message assistant"><div className="assistant-mini"><Sparkles size={14}/></div><div className="typing"><i/><i/><i/></div></div>}<div ref={bottom}/></div><div className="suggestions"><span>TRY ASKING</span>{['Who can join soon?','Show candidates in interview','What does our policy say about leave?'].map(q=><button key={q} onClick={()=>ask(q)}>{q}<ArrowUpRight size={12}/></button>)}</div><div className="chat-input-wrap"><input value={input} onChange={e=>setInput(e.target.value)} onKeyDown={e=>e.key==='Enter'&&!e.shiftKey&&(e.preventDefault(),ask())} placeholder="Ask about candidates, jobs, or policy..."/><button onClick={()=>ask()} disabled={!input.trim()||busy} aria-label="Send"><Send size={16}/></button></div><div className="chat-disclaimer"><ShieldCheck size={12}/> The assistant only uses your workspace sources. Always review answers.</div></section><aside className="assistant-side"><div className="panel side-card"><div className="side-card-title"><Sparkles size={16}/><b>What I can do</b></div><div className="capability"><span className="cap-icon blue"><Users size={15}/></span><div><b>Find candidates</b><small>Search your live pipeline data</small></div></div><div className="capability"><span className="cap-icon mint"><FileText size={15}/></span><div><b>Answer from policies</b><small>Cite uploaded source documents</small></div></div><div className="capability"><span className="cap-icon orange"><ShieldCheck size={15}/></span><div><b>Propose updates</b><small>Changes require your approval</small></div></div></div><div className="panel side-card data-card"><div className="side-card-title"><Activity size={16}/><b>Connected sources</b></div><div className="connected-row"><span className="connected-dot"/><span><b>Candidate database</b><small>Live · updates instantly</small></span><CheckCircle2 size={15}/></div><div className="connected-row"><span className="connected-dot doc"/><span><b>Policy documents</b><small>Indexed and searchable</small></span><CheckCircle2 size={15}/></div></div><div className="side-note"><ShieldCheck size={16}/><span>Confirm proposals in the browser where you requested them.</span></div></aside></div></>}
function WorkspaceSearch({ candidates, jobs, docs, close, selectResult }) {
  const [query, setQuery] = useState('');
  const term = query.trim().toLowerCase();
  const entries = [
    ...candidates.map(candidate => ({ type: 'candidate', label: candidate.name, detail: `${candidate.role || 'Unassigned'} · ${candidate.email}`, target: `candidate-${candidate.id}` })),
    ...jobs.map(job => ({ type: 'job', label: job.title, detail: `${job.department || 'Job'} · ${job.status}`, target: `job-${job.id}` })),
    ...docs.map(doc => ({ type: 'policy', label: doc.name, detail: 'Policy document', target: `policy-${doc.id}` })),
  ];
  const results = term ? entries.filter(entry => `${entry.label} ${entry.detail}`.toLowerCase().includes(term)).slice(0, 12) : [];
  return <Modal title="Search workspace" description="Find candidates, jobs, and policy documents by name." close={close}>
    <form className="workspace-search" onSubmit={event => { event.preventDefault(); if (results.length) selectResult(results[0]); }}>
      <Search size={16}/><input data-focus-first aria-label="Search candidates, jobs, and policies" value={query} onChange={event=>setQuery(event.target.value)} placeholder="Search candidates, jobs, and policies…"/>
    </form>
    <div className="workspace-results" aria-live="polite">
      {results.map(result => <button key={result.target} className="workspace-result" onClick={()=>selectResult(result)}>
        <span><b>{result.label}</b><small>{result.detail}</small></span><ChevronRight size={14}/>
      </button>)}
      {term && !results.length && <p>No results found.</p>}
    </div>
  </Modal>;
}

function Modal({ title, description, close, children }) {
  const titleId = useId();
  const modalRef = useRef(null);
  useEffect(() => {
    const previous = document.activeElement;
    const modal = modalRef.current;
    (modal.querySelector('[data-focus-first]') || modal).focus();
    return () => {
      if (previous instanceof HTMLElement && previous.isConnected) previous.focus();
    };
  }, []);
  const handleKey = event => {
    if (event.key === 'Escape') close();
    if (event.key !== 'Tab') return;
    const focusable = [...modalRef.current.querySelectorAll('button:not(:disabled), input:not(:disabled), select:not(:disabled), a[href]')].filter(element => element.getClientRects().length);
    const first = focusable[0];
    const last = focusable.at(-1);
    if (event.shiftKey && (document.activeElement === first || document.activeElement === modalRef.current)) {
      event.preventDefault();
      last?.focus();
    } else if (!event.shiftKey && document.activeElement === last) {
      event.preventDefault();
      first?.focus();
    }
  };
  return <div className="modal-backdrop" onMouseDown={event=>event.target===event.currentTarget&&close()}>
    <div className="modal" ref={modalRef} tabIndex={-1} role="dialog" aria-modal="true" aria-labelledby={titleId} onKeyDown={handleKey}>
      <div className="modal-head"><div><h2 id={titleId}>{title}</h2><p>{description}</p></div><button className="icon-btn" aria-label="Close dialog" onClick={close}><X size={18}/></button></div>
      {children}
    </div>
  </div>;
}
function ImportModal({close,done,onImported,flash}){const [file,setFile]=useState(null),[busy,setBusy]=useState(false),[report,setReport]=useState(null);const submit=async()=>{if(!file)return;setBusy(true);try{const fd=new FormData();fd.append('file',file);const r=await api('import/candidates/',{method:'POST',body:fd});setReport(r);onImported();flash(`Imported ${r.created} new candidates; updated ${r.updated}.`)}catch(e){flash(e.message)}finally{setBusy(false)}};return <Modal title="Import candidates" description="Upload a CSV and TalentDesk will normalize fields, clean names, and merge duplicates by email." close={close}><div className="upload-zone"><Upload size={22}/><b>{file?file.name:'Drop a CSV here or browse files'}</b><span>CSV files · Up to 5 MB</span><input type="file" accept=".csv,text/csv" onChange={e=>setFile(e.target.files[0])}/></div><div className="import-hints"><b>We’ll clean on import</b><span><Check size={13}/> Match common column names such as e-mail and full name</span><span><Check size={13}/> Normalize names, emails, and hiring stages</span><span><Check size={13}/> Update duplicates by email instead of adding twice</span></div>{report&&<div className="import-report"><b>Import complete</b><span>{report.created} created · {report.updated} updated · {report.skipped} skipped</span></div>}<div className="modal-actions"><button className="btn secondary" onClick={close}>Cancel</button><button className="btn primary" onClick={report?done:submit} disabled={(!file&&!report)||busy}>{busy?<LoaderCircle size={15} className="spin"/>:report?<Check size={15}/>:<Upload size={15}/>} {report?'Done':'Import candidates'}</button></div></Modal>}
function CandidateModal({jobs,close,done,flash,candidate}){const [form,setForm]=useState(()=>candidate?{name:candidate.name,email:candidate.email,role:candidate.role||'',location:candidate.location||'',stage:candidate.stage,notice_period_days:candidate.notice_period_days??'',job:candidate.job||''}:{name:'',email:'',role:'',location:'',stage:'Applied',notice_period_days:'',job:''}),[busy,setBusy]=useState(false);const set=(k,v)=>setForm({...form,[k]:v});const submit=async e=>{e.preventDefault();setBusy(true);try{await api(candidate?`candidates/${candidate.id}/`:'candidates/',{method:candidate?'PATCH':'POST',body:JSON.stringify({...form,notice_period_days:form.notice_period_days===''?null:Number(form.notice_period_days),job:form.job||null})});flash(candidate?'Candidate updated.':'Candidate added to your pipeline.');done()}catch(e){flash(e.message)}finally{setBusy(false)}};return <Modal title={candidate?'Edit candidate':'Add candidate'} description={candidate?'Update the candidate profile and hiring stage.':'Create a new profile in your hiring pipeline.'} close={close}><form className="form-grid" onSubmit={submit}><label>Full name<input required value={form.name} onChange={e=>set('name',e.target.value)} placeholder="e.g. Aanya Sharma"/></label><label>Email address<input required type="email" value={form.email} onChange={e=>set('email',e.target.value)} placeholder="aanya@email.com"/></label><label>Role<input value={form.role} onChange={e=>set('role',e.target.value)} placeholder="e.g. Product Designer"/></label><label>Location<input value={form.location} onChange={e=>set('location',e.target.value)} placeholder="City, country"/></label><label>Stage<select value={form.stage} onChange={e=>set('stage',e.target.value)}>{stages.map(s=><option key={s}>{s}</option>)}</select></label><label>Notice period (days)<input type="number" min="0" value={form.notice_period_days} onChange={e=>set('notice_period_days',e.target.value)} placeholder="e.g. 30"/></label><label className="full-span">Job opening<select value={form.job} onChange={e=>set('job',e.target.value)}><option value="">Unassigned</option>{jobs.map(j=><option value={j.id} key={j.id}>{j.title}</option>)}</select></label><div className="modal-actions full-span"><button type="button" className="btn secondary" onClick={close}>Cancel</button><button className="btn primary" disabled={busy}>{busy?<LoaderCircle size={15} className="spin"/>:<Plus size={15}/>} {candidate?'Save changes':'Add candidate'}</button></div></form></Modal>}
function JobModal({close,done,flash,job}){const [form,setForm]=useState(()=>job?{title:job.title,department:job.department||'',location:job.location||'',status:job.status}:{title:'',department:'',location:'',status:'Open'}),[busy,setBusy]=useState(false);const submit=async e=>{e.preventDefault();setBusy(true);try{await api(job?`jobs/${job.id}/`:'jobs/',{method:job?'PATCH':'POST',body:JSON.stringify(form)});flash(job?'Job updated.':'Job opening created.');done()}catch(e){flash(e.message)}finally{setBusy(false)}};return <Modal title={job?'Edit job opening':'Create job opening'} description={job?'Update job details or close this opening.':'Add a role to organize candidates and hiring activity.'} close={close}><form className="form-grid" onSubmit={submit}><label className="full-span">Job title<input required value={form.title} onChange={e=>setForm({...form,title:e.target.value})} placeholder="e.g. Agentic AI Engineer"/></label><label>Department<input value={form.department} onChange={e=>setForm({...form,department:e.target.value})} placeholder="Engineering"/></label><label>Location<input value={form.location} onChange={e=>setForm({...form,location:e.target.value})} placeholder="Remote / city"/></label>{job&&<label>Status<select value={form.status} onChange={e=>setForm({...form,status:e.target.value})}><option>Open</option><option>Paused</option><option>Closed</option></select></label>}<div className="modal-actions full-span"><button type="button" className="btn secondary" onClick={close}>Cancel</button><button className="btn primary" disabled={busy}>{busy?<LoaderCircle size={15} className="spin"/>:<Plus size={15}/>} {job?'Save changes':'Create job'}</button></div></form></Modal>}

createRoot(document.getElementById('root')).render(<App/>);

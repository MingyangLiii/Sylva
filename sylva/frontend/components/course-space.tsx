"use client";
import {useEffect,useState} from "react";
import Link from "next/link";
import {Globe2,Plus,Search,Share2,X} from "lucide-react";
import {api,Course,PageResult,json} from "@/lib/api";
import {useAuth} from "./auth";
import {CourseCard} from "./course-card";
import {Empty,ErrorNotice,Loading,LoginRequired,Pagination} from "./ui";

export function CourseSpace({mine}:{mine:boolean}){
  const {user,loading:authLoading,error:authError}=useAuth();
  const [query,setQuery]=useState("");const [page,setPage]=useState(1);const [data,setData]=useState<PageResult|null>(null);
  const [busy,setBusy]=useState(true);const [error,setError]=useState("");const [revision,setRevision]=useState(0);
  const [sharing,setSharing]=useState(false);const [shareData,setShareData]=useState<PageResult|null>(null);const [sharePage,setSharePage]=useState(1);const [shareError,setShareError]=useState("");const [shareBusy,setShareBusy]=useState(false);const [actionId,setActionId]=useState<number|null>(null);const [notice,setNotice]=useState("");
  useEffect(()=>{
    if(mine&&(authLoading||!user))return;
    let alive=true;
    setBusy(true);setError("");
    const params=new URLSearchParams({page:String(page),page_size:"9",q:query.trim()});
    api<PageResult>(`/courses/${mine?"mine":"public"}?${params}`).then(r=>{if(alive)setData(r)}).catch(e=>{if(alive)setError(e.message)}).finally(()=>{if(alive)setBusy(false)});
    return ()=>{alive=false};
  },[mine,page,query,user,authLoading,revision]);
  useEffect(()=>{
    if(!sharing||!user)return;
    let alive=true;setShareBusy(true);setShareError("");
    api<PageResult>(`/courses/mine?page=${sharePage}&page_size=6`).then(r=>{if(alive)setShareData(r)}).catch(e=>{if(alive)setShareError(e.message)}).finally(()=>{if(alive)setShareBusy(false)});
    return ()=>{alive=false};
  },[sharing,user,sharePage,revision]);
  async function toggle(course:Course){
    if(actionId!==null)return;
    setActionId(course.id);setError("");setShareError("");setNotice("");
    try{await api(`/courses/${course.id}/visibility`,json("PATCH",{is_public:!course.is_public}));setNotice(course.is_public?"课程已取消分享。":"课程已分享至公共空间。");setRevision(v=>v+1)}
    catch(e){(sharing?setShareError:setError)((e as Error).message)}finally{setActionId(null)}
  }
  return <div className="page-content workspace-page">
    <div className="page-header"><div><h1>{mine?"个人空间":"公共空间"}</h1><p>{mine?"管理你的自学课程，按照自己的节奏探索。":"发现并学习其他用户分享的课程。"}</p></div>
      {mine?<Link className="btn primary" href="/courses/new"><Plus size={18}/> 创建课程</Link>:user?<button className="btn primary" onClick={()=>{setSharing(true);setSharePage(1)}}><Share2 size={17}/> 分享课程</button>:<Link className="btn primary" href="/login"><Share2 size={17}/> 分享课程</Link>}
    </div>
    {mine&&authLoading?<Loading/>:mine&&!user?authError?<ErrorNotice message={authError}/>:<LoginRequired/>:<>
      <div className="workspace-toolbar"><h2>{mine?"我的课程":"全部课程"} <span className="count">{data?.total??0}</span></h2><label className="search-box"><Search size={18}/><input aria-label="搜索课程" placeholder="搜索课程" value={query} onChange={e=>{setQuery(e.target.value);setPage(1)}}/></label></div>
      {notice&&<div role="status" className="success-notice">{notice}</div>}{error&&<ErrorNotice message={error}/>}
      {busy?<Loading/>:!data?.items.length?<Empty title={query?"没有匹配的课程":mine?"还没有课程":"还没有公开课程"} description={query?"试试其他关键词。":mine?"创建属于你的第一门自学课程。":"等待社区分享新的学习内容。"} action={mine&&!query?<Link href="/courses/new" className="btn primary"><Plus size={17}/> 创建课程</Link>:undefined}/>:<>
        <div className={actionId!==null?"course-grid updating":"course-grid"}>{data.items.map(c=><CourseCard key={c.id} course={c} mine={mine} onShare={()=>toggle(c)}/>)}</div><Pagination page={page} total={data.total} size={data.page_size} onChange={setPage}/>
      </>}
    </>}
    {sharing&&<div className="modal-backdrop" onClick={()=>setSharing(false)}><section role="dialog" aria-modal="true" aria-labelledby="share-title" className="modal" onClick={e=>e.stopPropagation()}>
      <div className="section-heading"><div><h2 id="share-title">分享个人课程</h2><p>公开后，其他用户可以阅读课程内容。</p></div><button className="icon-btn" onClick={()=>setSharing(false)} aria-label="关闭"><X size={22}/></button></div>
      {notice&&<div className="success-notice" role="status">{notice}</div>}{shareError&&<ErrorNotice message={shareError}/>}
      {shareBusy?<Loading/>:!shareData?.items.length?<Empty title="暂无可分享的课程" description="先创建一门课程。" action={<Link href="/courses/new" className="btn primary">创建课程</Link>}/>:<div className="share-list">{shareData.items.map(c=><div className="share-row" key={c.id}><div><strong>{c.title}</strong><small>{c.is_public?"已公开":"仅自己可见"} · {c.chapter_count} 章节</small></div><button className="btn secondary small" disabled={actionId!==null} onClick={()=>toggle(c)}><Globe2 size={15}/>{c.is_public?"取消分享":"公开分享"}</button></div>)}</div>}
      {shareData&&<Pagination page={sharePage} total={shareData.total} size={shareData.page_size} onChange={setSharePage}/>}
    </section></div>}
  </div>
}

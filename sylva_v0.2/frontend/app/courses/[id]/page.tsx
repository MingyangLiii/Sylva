"use client";
import {useParams} from "next/navigation";
import Link from "next/link";
import {useEffect,useRef,useState} from "react";
import {ArrowLeft,ArrowRight,BookOpen,Check,ChevronLeft,ChevronRight,Globe2,Lock,Menu,Share2,X} from "lucide-react";
import ReactMarkdown from "react-markdown";
import remarkGfm from "remark-gfm";
import {api,CourseDetail,json} from "@/lib/api";
import {useAuth} from "@/components/auth";
import {Brand} from "@/components/shell";
import {ErrorNotice,Loading} from "@/components/ui";

export default function Reader(){
  const {id}=useParams<{id:string}>();
  const {user,loading:authLoading}=useAuth();
  const [course,setCourse]=useState<CourseDetail|null>(null);const [index,setIndex]=useState(0);
  const [error,setError]=useState("");const [pending,setPending]=useState(false);const [drawer,setDrawer]=useState(false);const [loading,setLoading]=useState(true);
  useEffect(()=>{if(authLoading)return;let alive=true;setLoading(true);setError("");setCourse(null);
    api<CourseDetail>(`/courses/${id}`).then(r=>{if(alive){setCourse(r);setIndex(Math.max(0,r.chapters.findIndex(c=>!c.completed)))}}).catch(e=>{if(alive)setError(e.message)}).finally(()=>{if(alive)setLoading(false)});
    return ()=>{alive=false}
  },[id,user,authLoading]);
  const chapter=course?.chapters[index];
  const activeChapter=useRef<HTMLButtonElement>(null);
  useEffect(()=>{
    if(chapter)activeChapter.current?.scrollIntoView({block:"nearest",inline:"nearest"});
  },[chapter?.id,drawer,loading]);
  const owner=!!user&&user.id===course?.owner_id;
  function go(i:number){setIndex(i);setDrawer(false);window.scrollTo({top:0})}
  async function share(){
    if(!course)return;setPending(true);setError("");
    try{const r=await api<{is_public:boolean}>(`/courses/${course.id}/visibility`,json("PATCH",{is_public:!course.is_public}));setCourse(c=>c?{...c,is_public:r.is_public}:c)}
    catch(e){setError((e as Error).message)}finally{setPending(false)}
  }
  async function progress(){
    if(!course||!chapter)return;setPending(true);setError("");
    try{const r=await api<{completed:boolean}>(`/courses/${course.id}/chapters/${chapter.id}/progress`,json("PATCH",{completed:!chapter.completed}));
      setCourse(c=>{if(!c)return c;const chapters=c.chapters.map(ch=>ch.id===chapter.id?{...ch,completed:r.completed}:ch);return {...c,chapters,completed_count:chapters.filter(ch=>ch.completed).length}})
    }catch(e){setError((e as Error).message)}finally{setPending(false)}
  }
  if(loading||authLoading)return <Loading label="正在打开课程…"/>;
  if(!course||!chapter)return <div className="page-content narrow-page"><Link className="back-link" href="/public"><ArrowLeft size={16}/> 返回公共空间</Link><ErrorNotice message={error||"课程没有可阅读的章节。"}/></div>;
  return <div className="reader">
    <aside className={`reader-sidebar ${drawer?"reader-sidebar-open":""}`}>
      <Brand/><Link className="back-link" href={owner?"/personal":"/public"}><ArrowLeft size={16}/>{owner?"个人空间":"公共空间"}</Link>
      <div className="reader-course-label"><div className="card-symbol sage"><BookOpen size={22}/></div><h2>{course.title}</h2><p>{course.author} · {course.chapter_count} 章节</p></div>
      <div className="chapter-nav-title">课程目录 <button className="icon-btn mobile-only" aria-label="关闭目录" onClick={()=>setDrawer(false)}><X size={18}/></button></div>
      <nav className="chapter-list" aria-label="课程目录">{course.chapters.map((ch,i)=><button key={ch.id} ref={i===index?activeChapter:undefined} onClick={()=>go(i)} className={`chapter-item ${i===index?"active":""}`} aria-current={i===index?"page":undefined}><span className={`chapter-number ${ch.completed?"complete":""}`}>{ch.completed?<Check size={14}/>:String(i+1).padStart(2,"0")}</span><span>{ch.title}</span></button>)}</nav>
      <div className="reader-progress"><div><span>学习进度</span><strong>{course.completed_count}/{course.chapter_count}</strong></div><div className="progress-track"><div style={{width:`${100*course.completed_count/course.chapter_count}%`}}/></div></div>
    </aside>
    {drawer&&<button className="mobile-backdrop" aria-label="关闭目录" onClick={()=>setDrawer(false)}/>}
    <main className="reader-main">
      <header className="reader-header"><div><button className="icon-btn mobile-only" aria-label="打开目录" onClick={()=>setDrawer(true)}><Menu/></button><span className="breadcrumb">{course.title} <ChevronRight size={16}/> 第 {index+1} 章</span></div><div className="reader-actions">{owner&&<button className="btn secondary small" disabled={pending} onClick={share}><Share2 size={16}/>{course.is_public?"取消分享":"分享课程"}</button>}<span className="visibility">{course.is_public?<Globe2 size={14}/>:<Lock size={14}/>} {course.is_public?"公开":"私密"}</span></div></header>
      <article className="lesson"><div className="lesson-kicker">第 {index+1} / {course.chapter_count} 章</div><h1>{chapter.title}</h1><div className="lesson-meta">{course.level} · {course.category}{course.generation_mode==="template"?" · 离线模板":course.generation_mode==="llm"?" · AI 生成":""}</div>
        {error&&<ErrorNotice message={error}/>}
        <div className="markdown"><LessonBody key={chapter.id} content={chapter.content}/></div>
        <div className="lesson-completion">{user?<button className={`btn ${chapter.completed?"secondary":"primary"}`} disabled={pending} onClick={progress}><Check size={18}/>{chapter.completed?"已完成 · 取消标记":"标记为已完成"}</button>:<Link className="btn secondary" href={`/login?next=/courses/${course.id}`}>登录以记录学习进度</Link>}</div>
        <div className="lesson-navigation"><button className="btn secondary" disabled={index===0} onClick={()=>go(index-1)}><ChevronLeft size={17}/> 上一章</button><button className="btn secondary" disabled={index===course.chapters.length-1} onClick={()=>go(index+1)}>下一章 <ArrowRight size={17}/></button></div>
      </article>
    </main>
  </div>
}

function Material({text}:{text:string}){
  return <ReactMarkdown remarkPlugins={[remarkGfm]} components={{a:({children,href})=><a href={href} target="_blank" rel="noreferrer noopener">{children}</a>,img:({alt})=><span>{alt||"[图片]"}</span>}}>{text}</ReactMarkdown>;
}

function LessonBody({content}:{content:string}){
  const marker="\n\n## 参考答案与解析\n\n";
  const split=content.lastIndexOf(marker);
  if(split<0)return <Material text={content}/>;
  return <>
    <Material text={content.slice(0,split)}/>
    <details className="solutions">
      <summary>参考答案与解析</summary>
      <Material text={content.slice(split+marker.length)}/>
    </details>
  </>;
}

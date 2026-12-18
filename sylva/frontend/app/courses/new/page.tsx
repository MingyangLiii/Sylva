"use client";
import {useRouter,useSearchParams} from "next/navigation";
import {FormEvent,Suspense,useEffect,useState} from "react";
import Link from "next/link";
import {ArrowLeft,ArrowRight,Sparkles,LoaderCircle} from "lucide-react";
import {useAuth} from "@/components/auth";
import {api,json} from "@/lib/api";
import {ErrorNotice,Loading,LoginRequired} from "@/components/ui";

function CreateForm(){
  const params=useSearchParams();const router=useRouter();const {user,loading,error:authError}=useAuth();
  const [title,setTitle]=useState(params.get("topic")||"");
  const [goal,setGoal]=useState("");const [level,setLevel]=useState("入门");const [category,setCategory]=useState("个人学习");
  const [count,setCount]=useState(4);const [mode,setMode]=useState<string|null>(null);
  const [error,setError]=useState("");const [busy,setBusy]=useState(false);
  useEffect(()=>{api<{generation_mode:string}>("/health").then(r=>setMode(r.generation_mode)).catch(e=>setError(e.message))},[]);
  async function submit(e:FormEvent){
    e.preventDefault();setBusy(true);setError("");
    try{const c=await api<{id:number}>("/courses",json("POST",{title,goal,level,category,chapter_count:count}));router.push(`/courses/${c.id}`)}
    catch(e){setError((e as Error).message);setBusy(false)}
  }
  return <div className="page-content narrow-page">
    <Link className="back-link" href="/personal"><ArrowLeft size={16}/> 个人空间</Link>
    <div className="page-header"><div><h1>创建自学课程</h1><p>告诉林间书屋你的学习需求，生成适合自己的课程。</p></div></div>
    {loading?<Loading/>:!user?authError?<ErrorNotice message={authError}/>:<LoginRequired returnTo={`/courses/new?topic=${encodeURIComponent(title)}`}/>:<form className="form-card form-stack" onSubmit={submit}>
      <div className="form-note"><Sparkles size={18}/><div><strong>{mode==="llm"?"LLM 课程生成":mode==="template"?"离线模板模式":"检测生成服务…"}</strong><p>{mode==="llm"?"课程将按你的学习目标生成详细章节，请核实 AI 生成的内容。":mode==="template"?"无需 API Key 即可生成学习框架。配置 LLM 后可生成详细课程材料。":"正在获取后端配置。"}</p></div></div>
      <label>课程主题 <span className="required">*</span><input required maxLength={100} value={title} onChange={e=>setTitle(e.target.value)} placeholder="例如：从零开始学习 Python"/></label>
      <label>学习目标 <span className="optional">选填</span><textarea rows={4} maxLength={1000} value={goal} onChange={e=>setGoal(e.target.value)} placeholder="你希望通过这门课程掌握什么？"/></label>
      <div className="form-row"><label>学习难度<select value={level} onChange={e=>setLevel(e.target.value)}><option>入门</option><option>进阶</option><option>高级</option></select></label>
      <label>章节数量<select value={count} onChange={e=>setCount(Number(e.target.value))}>{[2,3,4,5,6,7,8].map(n=><option key={n} value={n}>{n} 章节</option>)}</select></label></div>
      <label>课程分类<input required maxLength={60} value={category} onChange={e=>setCategory(e.target.value)} placeholder="例如：计算机科学"/></label>
      {error&&<ErrorNotice message={error}/>}
      <div className="form-footer"><span>新课程默认仅自己可见。</span><button className="btn primary" disabled={busy||!title.trim()}>{busy?<><LoaderCircle size={17} className="spin"/> 生成中…</>:<>生成课程 <ArrowRight size={17}/></>}</button></div>
    </form>}
  </div>
}
export default function CreateCourse(){return <Suspense fallback={<Loading/>}><CreateForm/></Suspense>}

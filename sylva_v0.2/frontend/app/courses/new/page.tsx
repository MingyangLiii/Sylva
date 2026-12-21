"use client";
import {useRouter,useSearchParams} from "next/navigation";
import {FormEvent,Suspense,useEffect,useState} from "react";
import Link from "next/link";
import {ArrowLeft,ArrowRight,Sparkles,LoaderCircle} from "lucide-react";
import {useAuth} from "@/components/auth";
import {api,json,ApiError,Generation} from "@/lib/api";
import {ErrorNotice,Loading,LoginRequired} from "@/components/ui";

function CreateForm(){
  const params=useSearchParams();const router=useRouter();const {user,loading,error:authError}=useAuth();
  const [title,setTitle]=useState(params.get("topic")||"");
  const [goal,setGoal]=useState("");const [level,setLevel]=useState("入门");const [category,setCategory]=useState("个人学习");
  const [count,setCount]=useState(4);const [mode,setMode]=useState<string|null>(null);
  const [error,setError]=useState("");const [busy,setBusy]=useState(false);
  useEffect(()=>{api<{generation_mode:string}>("/health").then(r=>setMode(r.generation_mode)).catch(e=>setError(e.message))},[]);
  const [job,setJob]=useState<Generation|null>(null);
  const [checking,setChecking]=useState(true);
  const uid=user?.id;
  useEffect(()=>{
    if(!uid)return;
    let alive=true;
    api<Generation|null>("/course-generations/active")
      .then(active=>{if(alive)setJob(active)})
      .catch(e=>{if(alive)setError(e.message)})
      .finally(()=>{if(alive)setChecking(false)});
    return ()=>{alive=false};
  },[uid]);
  const jobId=job?.id;
  useEffect(()=>{
    if(!jobId||!uid)return;
    let alive=true;
    let timer:ReturnType<typeof setTimeout>;
    async function refresh(){
      try{
        const current=await api<Generation>(`/course-generations/${jobId}`);
        if(!alive)return;
        setError("");
        if(current.status==="failed"){setError(current.message);setJob(null);return}
        setJob(current);
        if(current.status==="done"){router.replace(`/courses/${current.course_id}`);return}
        timer=setTimeout(refresh,2000);
      }catch(e){
        if(!alive)return;
        if(e instanceof ApiError && [401,404].includes(e.status)){
          setJob(null);setError(e.message);return;
        }
        setError("暂时无法获取进度，正在重新连接…");
        timer=setTimeout(refresh,5000);
      }
    }
    void refresh();
    return ()=>{alive=false;clearTimeout(timer)};
  },[jobId,uid,router]);
  async function submit(e:FormEvent){
    e.preventDefault();
    if(busy||job||checking)return;
    setBusy(true);setError("");
    try{
      setJob(await api<Generation>("/course-generations",json("POST",{title,goal,level,category,chapter_count:count})));
    }catch(e){setError((e as Error).message)}
    finally{setBusy(false)}
  }
  return <div className="page-content narrow-page">
    <Link className="back-link" href="/personal"><ArrowLeft size={16}/> 个人空间</Link>
    <div className="page-header"><div><h1>创建自学课程</h1><p>告诉林间书屋你的学习需求，生成适合自己的课程。</p></div></div>
    {loading?<Loading/>:!user?authError?<ErrorNotice message={authError}/>:<LoginRequired returnTo={`/courses/new?topic=${encodeURIComponent(title)}`}/>:checking?<Loading label="正在检查生成进度…"/>:job?
      <section className="form-card form-stack generation" aria-live="polite">
        <div><h2>{job.title}</h2><p>{job.message}</p></div>
        <progress value={job.completed} max={job.total} aria-label="已完成章节"/>
        <div className="form-footer"><span>已完成 {job.completed} / {job.total} 章</span>
          <Link className="text-btn" href="/personal">返回个人空间 <ArrowRight size={16}/></Link>
        </div>
        <p>离开页面后仍会继续生成。完成后，课程将自动保存到个人空间。</p>
        {error&&<ErrorNotice message={error}/>}
      </section>:<form className="form-card form-stack" onSubmit={submit}>
      <div className="form-note"><Sparkles size={18}/><div><strong>{mode==="llm"?"LLM 课程生成":mode==="template"?"离线模板模式":"检测生成服务…"}</strong><p>{mode==="llm"?"先规划大纲，再逐章生成知识点、例子和练习解析。长课程需要更多时间，请核实 AI 生成的内容。":mode==="template"?"无需 API Key 即可生成学习框架。配置 LLM 后可生成详细课程材料。":"正在获取后端配置。"}</p></div></div>
      <label>课程主题 <span className="required">*</span><input required maxLength={100} value={title} onChange={e=>setTitle(e.target.value)} placeholder="例如：从零开始学习 Python"/></label>
      <label>学习目标 <span className="optional">选填</span><textarea rows={4} maxLength={1000} value={goal} onChange={e=>setGoal(e.target.value)} placeholder="你希望通过这门课程掌握什么？"/></label>
      <div className="form-row"><label>学习难度<select value={level} onChange={e=>setLevel(e.target.value)}><option>入门</option><option>进阶</option><option>高级</option></select></label>
      <label>章节数量<select value={count} onChange={e=>setCount(Number(e.target.value))}>{[2,3,4,5,6,7,8,12,16].map(n=><option key={n} value={n}>{n} 章节</option>)}</select></label></div>
      <label>课程分类<input required maxLength={60} value={category} onChange={e=>setCategory(e.target.value)} placeholder="例如：计算机科学"/></label>
      {error&&<ErrorNotice message={error}/>}
      <div className="form-footer"><span>新课程默认仅自己可见。</span><button className="btn primary" disabled={busy||!title.trim()}>{busy?<><LoaderCircle size={17} className="spin"/> 生成中…</>:<>生成课程 <ArrowRight size={17}/></>}</button></div>
    </form>}
  </div>
}
export default function CreateCourse(){return <Suspense fallback={<Loading/>}><CreateForm/></Suspense>}

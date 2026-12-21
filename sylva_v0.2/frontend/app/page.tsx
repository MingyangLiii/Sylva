"use client";
import {ArrowRight, BookOpen, Sparkles} from "lucide-react";
import Link from "next/link";
import {useRouter} from "next/navigation";
import {useEffect,useState} from "react";
import {api,Course,PageResult} from "@/lib/api";
import {CourseCard} from "@/components/course-card";
import {useAuth} from "@/components/auth";
import {Loading,ErrorNotice} from "@/components/ui";

const examples=["Python 编程入门","机器学习基础","如何高效学习"];
export default function Home(){
  const router=useRouter();
  const {user}=useAuth();
  const [topic,setTopic]=useState("");
  const [courses,setCourses]=useState<Course[]>([]);
  const [error,setError]=useState("");
  const [loading,setLoading]=useState(true);
  useEffect(()=>{api<PageResult>("/courses/public?page_size=3").then(r=>setCourses(r.items)).catch(e=>setError(e.message)).finally(()=>setLoading(false))},[]);
  function start(t=topic){if(t.trim())router.push("/courses/new?topic="+encodeURIComponent(t.trim()))}
  return <div className="home page-content">
    <div className="home-hero">
      <div className="hero-mark"><BookOpen size={30} strokeWidth={1.65}/></div>
      <h1>{user?`你好，${user.name}`:"今天想学习什么？"}</h1>
      <p>构建属于你的自学课程，在知识的森林里自由探索。</p>
      <form className="prompt-box" onSubmit={e=>{e.preventDefault();start()}}>
        <textarea aria-label="想学习的主题" placeholder="例如：我想从零开始学习机器学习…" value={topic} onChange={e=>setTopic(e.target.value)} maxLength={100} rows={3}/>
        <div className="prompt-actions"><span><Sparkles size={16}/> AI 课程创建</span><button className="btn primary" type="submit" disabled={!topic.trim()}>开始创建 <ArrowRight size={16}/></button></div>
      </form>
      <div className="example-row">{examples.map(t=><button key={t} className="suggestion" onClick={()=>start(t)}>{t}<ArrowUpRightIcon/></button>)}</div>
    </div>
    <section className="home-courses">
      <div className="section-heading"><div><h2>探索公共课程</h2><p>发现社区已经分享的学习内容。</p></div><Link href="/public" className="text-btn link-arrow">查看全部 <ArrowRight size={16}/></Link></div>
      {loading?<Loading/>:error?<ErrorNotice message={error}/>:<div className="course-grid">{courses.map(c=><CourseCard key={c.id} course={c}/>)}</div>}
    </section>
  </div>
}
function ArrowUpRightIcon(){return <ArrowRight size={13}/>}

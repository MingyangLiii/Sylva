"use client";
import Link from "next/link";
import {useEffect,useState} from "react";
import {Undo2} from "lucide-react";
import {api,Course,json,PageResult} from "@/lib/api";
import {ErrorNotice,Loading,Pagination} from "./ui";

export function SharedCourses(){
  const [page,setPage]=useState(1);
  const [data,setData]=useState<PageResult|null>(null);
  const [revision,setRevision]=useState(0);
  const [busy,setBusy]=useState(false);
  const [loading,setLoading]=useState(true);
  const [error,setError]=useState("");
  const [notice,setNotice]=useState("");

  useEffect(()=>{
    let alive=true;
    setLoading(true);setError("");
    api<PageResult>(`/courses/mine?shared_only=true&page=${page}&page_size=6`)
      .then(result=>{
        if(!alive)return;
        const last=Math.max(1,Math.ceil(result.total/result.page_size));
        if(page>last)setPage(last);
        else setData(result);
      })
      .catch(e=>{if(alive)setError(e.message)})
      .finally(()=>{if(alive)setLoading(false)});
    return ()=>{alive=false};
  },[page,revision]);

  async function withdraw(course:Course){
    if(busy)return;
    setBusy(true);setError("");setNotice("");
    try{
      await api(`/courses/${course.id}/visibility`,json("PATCH",{is_public:false}));
      setNotice(`已撤回「${course.title}」，课程和学习进度已保留。`);
      setRevision(n=>n+1);
    }catch(e){setError((e as Error).message)}
    finally{setBusy(false)}
  }

  return <section className="form-card shared-courses" aria-labelledby="shared-heading">
    <h2 id="shared-heading">已分享的课程 {data&&<span className="count">{data.total}</span>}</h2>
    <p>撤回后，课程只在你的个人空间可见。</p>
    {error&&<ErrorNotice message={error}/>}
    {notice&&<div role="status" className="success-notice">{notice}</div>}
    {loading?<Loading/>:data&&(!data.total?
      <p>暂无已分享的课程。<Link href="/personal" className="text-btn">前往个人空间</Link></p>:
      <>
        {data.items.map(course=><div className="share-row" key={course.id}>
          <Link href={`/courses/${course.id}`}>
            <strong>{course.title}</strong><small>{course.level} · {course.chapter_count} 章节</small>
          </Link>
          <button className="btn secondary small" disabled={busy} onClick={()=>withdraw(course)}>
            <Undo2 size={15}/>撤回分享
          </button>
        </div>)}
        <Pagination page={page} size={data.page_size} total={data.total} onChange={setPage}/>
      </>)}
  </section>;
}

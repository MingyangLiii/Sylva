"use client";
import Link from "next/link";
import {ArrowUpRight, BookOpen, Check, Code2, GraduationCap, Globe2, Lock, Sparkles, Trash2} from "lucide-react";
import {Course} from "@/lib/api";

export function CourseCard({course, mine=false, onShare, onDelete, disabled}:{course:Course;mine?:boolean;onShare?:()=>void;onDelete?:()=>void;disabled?:boolean}){
  const Icon=course.category.includes("计算机")?Code2:course.category.includes("人工智能")?Sparkles:course.category.includes("通识")?GraduationCap:BookOpen;
  const color=course.category.includes("人工智能")?"lavender":course.category.includes("通识")?"sand":"sage";
  const percent=course.chapter_count?Math.round(course.completed_count/course.chapter_count*100):0;
  return <article className="course-card">
    <Link href={`/courses/${course.id}`} className="card-link">
      <div className={`card-symbol ${color}`}><Icon size={24} strokeWidth={1.7}/></div>
      <div className="card-heading"><h3>{course.title}</h3><ArrowUpRight className="card-arrow" size={17}/></div>
      <p className="card-description">{course.description}</p>
      <div className="card-meta"><span>{course.category}</span><span>·</span><span>{course.level}</span><span>·</span><span>{course.chapter_count} 章节</span></div>
      {mine?<div className="progress-wrap"><div className="progress-track"><div style={{width:`${percent}%`}}/></div><small>{percent}%</small></div>:<div className="card-author">{course.author}</div>}
    </Link>
    {mine&&<div className="card-footer"><span className="visibility">{course.is_public?<Globe2 size={14}/>:<Lock size={14}/>} {course.is_public?"已公开":"私密"}</span><div className="card-actions"><button className="text-btn" disabled={disabled} onClick={onShare}>{course.is_public?<><Check size={14}/> 取消分享</>:"分享课程"}</button>
        {onDelete&&<button className="text-btn remove" onClick={onDelete} disabled={disabled}
          aria-label={`删除课程「${course.title}」`}><Trash2 size={14}/> 删除</button>}
      </div></div>}
  </article>
}

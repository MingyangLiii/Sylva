import Link from "next/link";
import {BookOpen, ChevronLeft, ChevronRight, LoaderCircle} from "lucide-react";
import {ReactNode} from "react";
export function Loading({label="正在加载…"}:{label?:string}){return <div className="state"><LoaderCircle size={23} className="spin"/><p>{label}</p></div>}
export function Empty({title,description,action}:{title:string;description:string;action?:ReactNode}){return <div className="state empty"><span className="empty-icon"><BookOpen size={26}/></span><h3>{title}</h3><p>{description}</p>{action}</div>}
export function LoginRequired({returnTo="/personal"}:{returnTo?:string}={}){return <Empty title="登录后继续" description="登录林间书屋，创建并管理自己的自学课程。" action={<Link className="btn primary" href={`/login?next=${encodeURIComponent(returnTo)}`}>登录 / 注册</Link>}/>}
export function ErrorNotice({message}:{message:string}){return <div role="alert" className="error-notice">{message}</div>}
export function Pagination({page,total,size,onChange}:{page:number;total:number;size:number;onChange:(p:number)=>void}){
  const max=Math.max(1,Math.ceil(total/size));
  if(max===1)return null;
  return <div className="pagination"><button className="btn secondary small" disabled={page<=1} onClick={()=>onChange(page-1)}><ChevronLeft size={16}/> 上一页</button><span>{page} / {max}</span><button className="btn secondary small" disabled={page>=max} onClick={()=>onChange(page+1)}>下一页 <ChevronRight size={16}/></button></div>;
}

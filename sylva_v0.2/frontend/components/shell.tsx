"use client";
import Link from "next/link";
import {usePathname} from "next/navigation";
import {BookOpen,ChevronRight,Compass,House,LibraryBig,Plus,UserRound,PanelLeft, X} from "lucide-react";
import {ReactNode,useState} from "react";
import {useAuth} from "./auth";

export function Brand(){return <Link href="/" className="brand"><span className="brand-mark"><BookOpen size={20} strokeWidth={1.9}/></span><span>林间书屋 <small>Sylva</small></span></Link>}
const nav=[{href:"/",label:"首页",icon:House},{href:"/public",label:"公共空间",icon:Compass},{href:"/personal",label:"个人空间",icon:LibraryBig}];
export function Shell({children}:{children:ReactNode}){
  const path=usePathname();
  const {user,loading}=useAuth();
  const [open,setOpen]=useState(false);
  const standalone=path==="/login" || /^\/courses\/\d+$/.test(path);
  if(standalone)return <>{children}</>;
  return <div className="shell">
    <header className="mobile-top"><Brand/><button className="icon-btn" onClick={()=>setOpen(v=>!v)} aria-label={open?"关闭导航":"打开导航"}>{open?<X/>:<PanelLeft/>}</button></header>
    {open&&<button className="mobile-backdrop" aria-label="关闭导航" onClick={()=>setOpen(false)}/>}
    <aside className={`sidebar ${open?"sidebar-open":""}`}>
      <div className="desktop-brand"><Brand/></div>
      <Link href="/courses/new" className="new-button" onClick={()=>setOpen(false)}><Plus size={18}/> 创建课程</Link>
      <nav aria-label="主导航" className="nav-list">
        {nav.map(({href,label,icon:Icon})=><Link key={href} href={href} onClick={()=>setOpen(false)} className={`nav-link ${path===href?"active":""}`} aria-current={path===href?"page":undefined}><Icon size={19} strokeWidth={1.8}/><span>{label}</span></Link>)}
      </nav>
      <div className="sidebar-bottom"><Link href={user?"/profile":"/login"} onClick={()=>setOpen(false)} className="profile-link"><span className="avatar">{user?user.name.slice(0,1):<UserRound size={17}/>}</span><span className="profile-name">{loading?"载入中":user?.name||"登录 / 注册"}<small>{user?"个人中心":"登录后开始学习"}</small></span><ChevronRight size={16}/></Link></div>
    </aside>
    <main className="main">{children}</main>
  </div>
}

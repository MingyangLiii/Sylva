"use client";
import {FormEvent,useEffect,useState} from "react";
import {useRouter} from "next/navigation";
import {ArrowLeft,ArrowRight} from "lucide-react";
import Link from "next/link";
import {Brand} from "@/components/shell";
import {useAuth} from "@/components/auth";
import {api,json,User} from "@/lib/api";
import {ErrorNotice} from "@/components/ui";
export default function Login(){
  const [mode,setMode]=useState<"login"|"register">("login");
  const [email,setEmail]=useState(""); const [password,setPassword]=useState(""); const [name,setName]=useState("");
  const [error,setError]=useState("");const [busy,setBusy]=useState(false);
  const {setUser}=useAuth();const router=useRouter();
  const [demoEnabled,setDemoEnabled]=useState(false);
  useEffect(()=>{api<{demo_enabled:boolean}>("/health").then(r=>setDemoEnabled(r.demo_enabled)).catch(()=>{})},[]);
  async function submit(e:FormEvent){e.preventDefault();await authenticate(email,password)}
  async function authenticate(mail:string,pass:string,demo=false){
    setBusy(true);setError("");
    try{const user=await api<User>(`/auth/${demo?"login":mode}`,json("POST",{email:mail,password:pass,...(mode==="register"&&!demo?{name}:{})}));setUser(user);const next=new URLSearchParams(window.location.search).get("next")||"/personal";router.push(/^\/(personal|profile|public|courses\/(new|\d+))(\?|$)/.test(next)?next:"/personal")}
    catch(e){setError((e as Error).message)}finally{setBusy(false)}
  }
  return <main className="login-layout"><header><Brand/><Link href="/" className="text-btn"><ArrowLeft size={16}/> 返回首页</Link></header><div className="login-card">
    <h1>{mode==="login"?"欢迎回来":"开启你的学习之旅"}</h1><p>{mode==="login"?"登录你的林间书屋账号。":"创建一个林间书屋账号。"}</p>
    <div className="tab-switch"><button className={mode==="login"?"selected":""} onClick={()=>{setMode("login");setError("")}}>登录</button><button className={mode==="register"?"selected":""} onClick={()=>{setMode("register");setError("")}}>注册</button></div>
    <form className="form-stack" onSubmit={submit}>
      {mode==="register"&&<label>昵称<input required maxLength={60} value={name} onChange={e=>setName(e.target.value)} placeholder="你的昵称" autoComplete="nickname"/></label>}
      <label>邮箱<input required type="email" value={email} onChange={e=>setEmail(e.target.value)} placeholder="name@example.com" autoComplete="email"/></label>
      <label>密码<input required type="password" minLength={8} maxLength={128} value={password} onChange={e=>setPassword(e.target.value)} placeholder="至少 8 个字符" autoComplete={mode==="login"?"current-password":"new-password"}/></label>
      {error&&<ErrorNotice message={error}/>}
      <button className="btn primary full" disabled={busy}>{busy?"请稍候…":mode==="login"?"登录":"注册并登录"}<ArrowRight size={17}/></button>
    </form>{demoEnabled&&<><div className="login-divider"><span>或</span></div>
    <button className="btn secondary full" disabled={busy} onClick={()=>authenticate("demo@sylva.local","SylvaDemo2026!",true)}>体验示例账号</button>
    <p className="login-hint">演示账号为本地开发测试提供，不用于生产环境。</p></>}
  </div></main>
}

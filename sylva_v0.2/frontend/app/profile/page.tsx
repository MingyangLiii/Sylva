"use client";
import {useRouter} from "next/navigation";
import {FormEvent,useEffect,useState} from "react";
import {SharedCourses} from "@/components/shared-courses";
import {LogOut,Save} from "lucide-react";
import {useAuth} from "@/components/auth";
import {api,json,User} from "@/lib/api";
import {ErrorNotice,Loading,LoginRequired} from "@/components/ui";
export default function Profile(){
  const {user,loading,error:authError,setUser,logout}=useAuth();const router=useRouter();
  const [name,setName]=useState("");const [bio,setBio]=useState("");
  const [busy,setBusy]=useState(false);const [error,setError]=useState("");const [success,setSuccess]=useState(false);
  useEffect(()=>{if(user){setName(user.name);setBio(user.bio)}},[user]);
  async function save(e:FormEvent){e.preventDefault();setBusy(true);setError("");setSuccess(false);try{setUser(await api<User>("/auth/me",json("PATCH",{name,bio})));setSuccess(true)}catch(e){setError((e as Error).message)}finally{setBusy(false)}}
  async function signOut(){setBusy(true);try{await logout();router.push("/")}catch(e){setError((e as Error).message);setBusy(false)}}
  return <div className="page-content narrow-page"><div className="page-header"><div><h1>个人中心</h1><p>管理个人资料和已分享的课程。</p></div></div>
    {loading?<Loading/>:!user?authError?<ErrorNotice message={authError}/>:<LoginRequired returnTo="/profile"/>:<>
      <form className="form-card form-stack" onSubmit={save}><div className="profile-header"><span className="avatar large">{user.name.slice(0,1)}</span><div><h2>{user.name}</h2><p>{user.email}</p></div></div><label>昵称<input value={name} onChange={e=>setName(e.target.value)} required maxLength={60}/></label><label>邮箱<input value={user.email} readOnly disabled/></label><label>个人简介<textarea rows={4} maxLength={400} value={bio} onChange={e=>setBio(e.target.value)}/></label>
      {error&&<ErrorNotice message={error}/>} {success&&<div className="success-notice" role="status">个人资料已保存。</div>}
      <div className="form-footer"><span/><button className="btn primary" disabled={busy}><Save size={17}/> 保存资料</button></div></form>
      <SharedCourses key={user.id}/>
      <div className="account-actions"><div><h2>账号操作</h2><p>退出当前登录会话。</p></div><button className="btn secondary danger" onClick={signOut} disabled={busy}><LogOut size={17}/> 退出登录</button></div>
    </>}
  </div>
}

"use client";
import {createContext,useContext,useEffect,useState,ReactNode,useCallback} from "react";
import {api,ApiError,json,User} from "@/lib/api";
type Auth = {user:User|null; loading:boolean; error:string; setUser:(u:User|null)=>void; logout:()=>Promise<void>; refresh:()=>Promise<void>};
const AuthContext=createContext<Auth|null>(null);
export function AuthProvider({children}:{children:ReactNode}){
  const [user,setUser]=useState<User|null>(null);
  const [loading,setLoading]=useState(true);
  const [error,setError]=useState("");
  const refresh=useCallback(async()=>{
    setLoading(true); setError("");
    try{setUser(await api<User>("/auth/me"))}
    catch(e){setUser(null);if(!(e instanceof ApiError && e.status===401))setError(e instanceof Error?e.message:"账号服务不可用")}
    finally{setLoading(false)}
  },[]);
  useEffect(()=>{void refresh()},[refresh]);
  async function logout(){await api("/auth/logout",json("POST"));setUser(null)}
  return <AuthContext.Provider value={{user,loading,error,setUser,logout,refresh}}>{children}</AuthContext.Provider>;
}
export function useAuth(){const a=useContext(AuthContext);if(!a)throw new Error("AuthProvider missing");return a}

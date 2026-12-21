import type {Metadata} from "next";
import "./globals.css";
import {AuthProvider} from "@/components/auth";
import {Shell} from "@/components/shell";

export const metadata:Metadata={title:"林间书屋 Sylva",description:"以自己的节奏探索知识，用 AI 构建个性化自学课程。"};
export default function RootLayout({children}:{children:React.ReactNode}){
  return <html lang="zh-CN"><body><AuthProvider><Shell>{children}</Shell></AuthProvider></body></html>
}

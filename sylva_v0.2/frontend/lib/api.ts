export type User = {id:number; email:string; name:string; bio:string};
export type Course = {
  id:number; owner_id:number; author:string; title:string; description:string;
  level:string; category:string; is_public:boolean; chapter_count:number; completed_count:number;
  generation_mode:"manual"|"template"|"llm"; created_at:string;
};
export type Chapter = {id:number; course_id:number; position:number; title:string; content:string; completed:boolean};
export type CourseDetail = Course & {chapters:Chapter[]};
export type PageResult = {items:Course[]; total:number; page:number; page_size:number};

export class ApiError extends Error {
  constructor(public status:number, message:string){super(message)}
}
export async function api<T>(path:string, init?:RequestInit):Promise<T>{
  const response = await fetch(`/api${path}`,{
    ...init, credentials:"same-origin", cache:"no-store",
    headers:{"Content-Type":"application/json",...init?.headers}
  });
  const data = await response.json().catch(()=>null);
  if(!response.ok){
    const msg = typeof data?.detail === "string" ? data.detail :
      Array.isArray(data?.detail) ? "请检查输入内容是否满足要求。" : "服务暂时不可用，请检查后端是否启动。";
    throw new ApiError(response.status,msg);
  }
  return data as T;
}
export const json = (method:string, data?:unknown): RequestInit =>
  ({method, ...(data===undefined?{}:{body:JSON.stringify(data)})});

export type Generation = {
  id:string; title:string; status:"running"|"failed"|"done";
  completed:number; total:number; message:string; course_id:number|null;
};

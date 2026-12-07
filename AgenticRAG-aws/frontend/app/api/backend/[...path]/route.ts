import { auth } from "../../../../auth";
import { SignJWT } from "jose";
export const runtime="nodejs";
export const dynamic="force-dynamic";
async function proxy(req:Request, ctx:{params:Promise<{path:string[]}>}){
  const session=await auth();
  if(!session?.user?.email) return new Response("Unauthorized",{status:401});
  const secret=process.env.API_TOKEN_SECRET;
  if(!secret || secret.startsWith("replace-") || secret.length<32) return new Response("Configure API_TOKEN_SECRET",{status:500});
  if(req.method!=="GET" && req.headers.get("origin")!==new URL(process.env.AUTH_URL||"http://localhost:3000").origin) return new Response("Invalid origin",{status:403});
  const {path}=await ctx.params;
  const route=path.join("/");
  if(!/^(sync|documents(?:\/[0-9a-f-]{36})?|chat(?:\/stream|\/[0-9a-f-]{36})?)$/.test(route)) return new Response("Not found",{status:404});
  const token=await new SignJWT({}).setProtectedHeader({alg:"HS256"}).setSubject(session.user.email).setIssuer("rag-frontend").setAudience("rag-backend").setIssuedAt().setExpirationTime("2m").sign(new TextEncoder().encode(secret));
  const headers=new Headers({authorization:`Bearer ${token}`});
  const contentType=req.headers.get("content-type"); if(contentType) headers.set("content-type",contentType);
  const body=req.method==="GET"||req.method==="DELETE"?undefined:await req.arrayBuffer();
  const result=await fetch(`${process.env.BACKEND_URL||"http://localhost:8000"}/api/${route}`,{method:req.method,headers,body,cache:"no-store"});
  return new Response(result.body,{status:result.status,headers:{"content-type":result.headers.get("content-type")||"application/json","cache-control":"no-cache"}});
}
export {proxy as GET,proxy as POST,proxy as DELETE};

import { auth, signOut } from "../auth";
import { redirect } from "next/navigation";
import Workspace from "./workspace";
export const dynamic="force-dynamic";
export default async function Page(){const session=await auth();if(!session?.user)redirect("/login");return <><header><div><strong>Enterprise Knowledge</strong><small>Agentic RAG · Architecture 2 — AWS</small></div><form action={async()=>{"use server";await signOut({redirectTo:"/login"});}}><button className="secondary">Sign out</button></form></header><Workspace/></>}

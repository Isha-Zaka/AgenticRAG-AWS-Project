import { signIn } from "../../auth";
import { AuthError } from "next-auth";
import { redirect } from "next/navigation";
export const dynamic="force-dynamic";
export default async function Login({searchParams}:{searchParams:Promise<{error?:string}>}){
 const {error}=await searchParams;
 return <main className="login"><h1>Knowledge Assistant</h1><p>Sign in to your local learning workspace.</p><form action={async(form)=>{"use server";try{await signIn("credentials",{email:form.get("email"),password:form.get("password"),redirectTo:"/"});}catch(e){if(e instanceof AuthError) redirect("/login?error=1");throw e;}}}><label>Email<input name="email" type="email" defaultValue="employee@example.com" required/></label><label>Password<input name="password" type="password" required/></label>{error&&<p role="alert">Invalid credentials.</p>}<button>Sign in</button></form></main>
}

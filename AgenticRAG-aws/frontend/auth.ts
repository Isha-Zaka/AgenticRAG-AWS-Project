import NextAuth from "next-auth";
import Credentials from "next-auth/providers/credentials";
import { timingSafeEqual } from "node:crypto";
export const { handlers, auth, signIn, signOut } = NextAuth({
  session: { strategy: "jwt" },
  pages: { signIn: "/login" },
  providers: [Credentials({credentials:{email:{},password:{}},authorize(c){
    const expected=process.env.DEMO_PASSWORD;
    if(!expected || expected.startsWith("replace-")) return null;
    const a=Buffer.from(String(c.password??"")), b=Buffer.from(expected);
    if(c.email!=="employee@example.com" || a.length!==b.length || !timingSafeEqual(a,b)) return null;
    return {id:"employee-demo",email:"employee@example.com",name:"Demo Employee"};
  }})]
});

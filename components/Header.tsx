"use client";
import Link from "next/link";
import {usePathname} from "next/navigation";
import {Leaf, Menu, X, ChevronDown} from "lucide-react";
import {useState} from "react";
const links=[["Map explorer","/"],["Community","/community"],["AI centre","/ai"],["Insights","/insights"],["Data sources","/sources"]];
export default function Header(){
 const path=usePathname();const [open,setOpen]=useState(false);
 return <header className="site-header"><div className="header-inner">
 <Link className="brand" href="/" onClick={()=>setOpen(false)}><span className="brand-mark"><Leaf size={25} strokeWidth={2.2}/></span><span>Poshan<span className="brand-ai">AI</span><small>Nutrition Intelligence</small></span></Link>
 <nav className={open?"nav open":"nav"} aria-label="Main navigation">{links.map(([label,href])=><Link key={href} href={href} onClick={()=>setOpen(false)} className={path===href?"active":""}>{label}</Link>)}<Link className="mobile-extra" href="/surveys" onClick={()=>setOpen(false)}>Survey management</Link><Link className="mobile-extra" href="/about" onClick={()=>setOpen(false)}>About</Link></nav>
 <details className="workspace-menu"><summary><span className="workspace-avatar">P</span><span>Workspace</span><ChevronDown size={15}/></summary><div className="menu-items"><Link href="/surveys">Survey management</Link><Link href="/about">About PoshanAI</Link><Link href="/explore">Explore India</Link></div></details>
 <button className="mobile-toggle" onClick={()=>setOpen(!open)} aria-label="Toggle navigation">{open?<X/>:<Menu/>}</button>
 </div></header>;
}


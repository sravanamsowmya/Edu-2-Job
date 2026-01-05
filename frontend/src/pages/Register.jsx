import { useState } from "react";
import { register } from "../services/api";
import { useNavigate } from "react-router-dom";
export default function Register(){
  const [name,setName]=useState("");
  const [email,setEmail]=useState("");
  const [password,setPassword]=useState("");
  const nav = useNavigate();
  async function submit(e){
    e.preventDefault();
    const res = await register({name,email,password});
    if(res.message==="User registered") nav("/login");
    else alert(res.message || "Error");
  }
  return <form onSubmit={submit}>
    <h2>Register</h2>
    <input value={name} onChange={e=>setName(e.target.value)} placeholder="Name" required/>
    <input value={email} onChange={e=>setEmail(e.target.value)} placeholder="Email" required/>
    <input value={password} onChange={e=>setPassword(e.target.value)} placeholder="Password" required type="password"/>
    <button>Register</button>
  </form>;
}

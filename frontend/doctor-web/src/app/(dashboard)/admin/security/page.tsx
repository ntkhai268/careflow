"use client";

import {useEffect,useState} from "react";
import Link from "next/link";
import {api} from "@/lib/api";
interface Staff {id:string;username:string;email:string;role:string;status:string;passkey_count:number}
interface MailStatus {webhookConfigured:boolean;pendingTooLong:number;counts:{state:string;delivery_status:string;count:number}[]}
export default function AdminSecurityPage() {
  const [staff,setStaff]=useState<Staff[]>([]),[query,setQuery]=useState("");
  const [mail,setMail]=useState<MailStatus>();
  const [selected,setSelected]=useState<Staff|null>(null),[reference,setReference]=useState("");
  const [recover,setRecover]=useState(false),[confirmed,setConfirmed]=useState(false),[busy,setBusy]=useState(false);
  const [activation,setActivation]=useState("");
  const [error,setError]=useState("");
  async function load(search=query) {
    setError("");
    try {
      const [accounts,delivery]=await Promise.all([
        api.get<Staff[]>(`/api/auth/staff-passkeys/accounts?query=${encodeURIComponent(search)}`),
        api.get<MailStatus>("/api/auth/mail/operations")]);
      setStaff(accounts.data);setMail(delivery.data);
    } catch(e) {setError(e instanceof Error?e.message:"Không tải được dữ liệu.");}
  }
  useEffect(()=>{void load("");},[]);
  async function issue(event:React.FormEvent) {
    event.preventDefault();if(!selected||!confirmed)return;setBusy(true);setError("");
    try {
      const response=await api.post<{activationCode:string}>("/api/auth/staff-passkeys/grants",{userId:selected.id,recover,identityCheckReference:reference.trim()});
      setActivation(response.data.activationCode);await load();
    } catch(e) {setError(e instanceof Error?e.message:"Không cấp được quyền.");}
    finally {setBusy(false);}
  }
  function close() {setSelected(null);setActivation("");setReference("");setConfirmed(false);setRecover(false);}
  return <div className="space-y-5 pb-12">
    <header className="rounded-xl border border-[#D5E0E6] bg-white p-5 shadow-xs">
      <h1 className="text-xl font-bold text-[#17242D]">Bảo mật tài khoản nội bộ</h1>
      <p className="mt-1 max-w-3xl text-sm leading-6 text-[#4D626E]">Quản trị viên phải đăng nhập bằng passkey trong vòng 5 phút trước khi cấp quyền. Kiểm tra danh tính nhân viên theo quy trình của cơ sở y tế; ghi mã phiếu hoặc căn cứ kiểm tra, không ghi số giấy tờ nhạy cảm.</p>
      <div className="mt-4 flex flex-wrap gap-4 text-sm font-semibold text-[#0277A8]"><Link href="/account/security" className="hover:text-[#00577E] hover:underline">Passkey của tôi</Link><Link href="/login/methods" className="hover:text-[#00577E] hover:underline">Đăng nhập lại bằng passkey</Link><Link href="/staff-enrollment" className="hover:text-[#00577E] hover:underline">Trang thiết lập cho nhân viên</Link></div>
    </header>
    {error&&<p role="alert" className="rounded-xl border border-[#BA1A1A]/25 bg-[#FFDAD6] p-4 text-sm font-semibold text-[#BA1A1A]">{error}</p>}
    <form onSubmit={e=>{e.preventDefault();void load();}} className="flex gap-3"><input aria-label="Tìm nhân viên" className="min-w-0 flex-1 rounded-xl border border-[#D5E0E6] bg-white px-4 py-2.5 text-sm text-[#17242D] outline-none placeholder:text-[#667985] focus:border-[#0277A8] focus:ring-2 focus:ring-[#0277A8]/15" placeholder="Tìm tài khoản hoặc email nhân viên" value={query} maxLength={100} onChange={e=>setQuery(e.target.value)}/><button className="cursor-pointer rounded-xl bg-[#0277A8] px-5 py-2.5 text-sm font-semibold text-white transition-colors hover:bg-[#00577E]">Tìm kiếm</button></form>
    <div className="overflow-x-auto rounded-xl border border-[#D5E0E6] bg-white shadow-xs"><table className="w-full text-left text-sm"><thead><tr className="border-b border-[#D5E0E6] bg-[#F5F8FA] text-[#4D626E]"><th className="p-4">Tài khoản</th><th className="p-4">Email</th><th className="p-4">Vai trò</th><th className="p-4">Passkey</th><th className="p-4">Thao tác</th></tr></thead><tbody>{staff.map(user=><tr className="border-b border-[#D5E0E6]/60 last:border-0" key={user.id}><td className="p-4 font-semibold text-[#17242D]">{user.username}</td><td className="p-4 text-[#17242D]">{user.email}</td><td className="p-4 text-[#4D626E]">{user.role}</td><td className="p-4 text-[#17242D]">{user.passkey_count}</td><td className="p-4"><button disabled={user.status!=="ACTIVE"} className="cursor-pointer rounded-xl bg-[#DDF3FC] px-4 py-2 text-xs font-semibold text-[#00577E] transition-colors hover:bg-[#B6E4F7] disabled:opacity-40" onClick={()=>{setSelected(user);setRecover(user.passkey_count>0);setActivation("");setError("");}}>Cấp / khôi phục passkey</button></td></tr>)}</tbody></table>{!staff.length&&<p className="p-4 text-sm text-[#667985]">Không có tài khoản phù hợp.</p>}</div>
    {mail&&<section className="rounded-xl border border-[#D5E0E6] bg-white p-5 shadow-xs"><h2 className="font-semibold text-[#17242D]">Tình trạng email bảo mật</h2><p className="mt-2 text-sm text-[#4D626E]">{mail.webhookConfigured?"Đã cấu hình xác thực webhook; kiểm tra sự kiện nhận được để đối chiếu giao thư.":"Chưa cấu hình webhook: mới theo dõi được việc Resend chấp nhận gửi, chưa xác nhận thư tới hộp nhận."}</p><p className="mt-2 text-sm text-[#17242D]">Email chờ quá 2 phút: {mail.pendingTooLong}</p><ul className="mt-3 text-sm text-[#4D626E]">{mail.counts.map(row=><li key={row.state+row.delivery_status}>{row.state} / {row.delivery_status}: {row.count}</li>)}</ul></section>}
    {selected&&<div role="dialog" aria-modal="true" aria-labelledby="grant-title" className="fixed inset-0 z-50 grid place-items-center bg-[#0B2534]/50 p-4 backdrop-blur-xs"><div className="max-h-[90dvh] w-full max-w-lg overflow-y-auto rounded-xl border border-[#D5E0E6] bg-white p-6 shadow-2xl"><h2 id="grant-title" className="text-xl font-bold text-[#17242D]">Passkey cho {selected.username}</h2>{activation?<><p className="mt-4 text-sm leading-6 text-[#4D626E]">Mã cấp quyền đã được xếp gửi tới email nhân viên. Trao riêng mã kích hoạt dưới đây sau khi kiểm tra danh tính; mã chỉ hiện ở lần này và hết hạn sau 15 phút.</p><p className="mt-4 break-all rounded-xl border border-[#8BD2EE]/50 bg-[#DDF3FC] p-4 font-mono text-[#00577E]" aria-label="Mã kích hoạt một lần">{activation}</p><button className="mt-5 cursor-pointer rounded-xl bg-[#0277A8] px-5 py-2.5 text-sm font-semibold text-white transition-colors hover:bg-[#00577E]" onClick={close}>Đã trao mã, đóng</button></>:<form onSubmit={issue} className="mt-4 space-y-4"><label className="block text-xs font-bold uppercase tracking-wider text-[#4D626E]">Căn cứ kiểm tra danh tính<input className="mt-2 w-full rounded-xl border border-[#D5E0E6] bg-white px-4 py-2.5 text-sm text-[#17242D] outline-none focus:border-[#0277A8] focus:ring-2 focus:ring-[#0277A8]/15" required minLength={8} maxLength={300} value={reference} onChange={e=>setReference(e.target.value)} placeholder="Ví dụ: mã phiếu hỗ trợ, đối chiếu trực tiếp"/></label><label className="flex gap-3 text-sm text-[#17242D]"><input type="checkbox" checked={recover} onChange={e=>setRecover(e.target.checked)}/>Khôi phục do mất khóa — thu hồi các passkey và phiên cũ ngay khi cấp quyền.</label><label className="flex gap-3 text-sm text-[#17242D]"><input type="checkbox" required checked={confirmed} onChange={e=>setConfirmed(e.target.checked)}/>Tôi đã kiểm tra đúng nhân viên và sẽ trao mã kích hoạt qua kênh riêng.</label>{error&&<p role="alert" className="text-sm font-semibold text-[#BA1A1A]">{error}</p>}<div className="flex justify-end gap-3"><button type="button" disabled={busy} className="cursor-pointer rounded-xl border border-[#D5E0E6] bg-white px-4 py-2.5 text-sm font-semibold text-[#17242D] hover:bg-[#F5F8FA]" onClick={close}>Hủy</button><button disabled={busy||!confirmed} className="cursor-pointer rounded-xl bg-[#0277A8] px-5 py-2.5 text-sm font-semibold text-white transition-colors hover:bg-[#00577E] disabled:opacity-50">{busy?"Đang cấp quyền…":"Cấp quyền và gửi email"}</button></div></form>}</div></div>}
  </div>;
}

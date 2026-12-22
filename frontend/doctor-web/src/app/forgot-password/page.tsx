import Link from "next/link";
import HospitalAuthLayout, { HospitalAuthBrand } from "@/components/HospitalAuthLayout";

export default function Page() {
  return <HospitalAuthLayout>
    <HospitalAuthBrand />
    <h1 className="mt-6 text-xl font-bold text-[#17242D]">Quên mật khẩu</h1>
    <p className="mt-4 text-sm leading-6 text-[#4D626E]">Tính năng khôi phục mật khẩu trên web chưa khả dụng. Vui lòng liên hệ bộ phận quản trị hệ thống để được hỗ trợ.</p>
    <Link href="/login" className="mt-6 inline-block text-sm font-semibold text-[#0277A8] underline">Quay lại đăng nhập</Link>
  </HospitalAuthLayout>;
}

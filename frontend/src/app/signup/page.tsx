import { Suspense } from "react";
import { AuthPortal } from "@/components/auth/auth-portal";

export default function SignUpPage() {
  return (
    <Suspense fallback={<div className="min-h-screen bg-[#f4efe6]" />}>
      <AuthPortal initialMode="signup" />
    </Suspense>
  );
}

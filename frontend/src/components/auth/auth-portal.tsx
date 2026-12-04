"use client";

import React, { useState, useRef, useEffect } from "react";
import Link from "next/link";
import { useRouter, useSearchParams } from "next/navigation";
import {
  ArrowLeft,
  ArrowRight,
  Check,
  Lock,
  RotateCcw,
  ShieldCheck,
  User,
  Briefcase,
  UserPlus,
  LogIn,
} from "lucide-react";
import { useAuth, DEMO_OTP } from "@/lib/auth-context";
import type { Language } from "@/types/citizen";
import { Logo } from "@/components/ui/logo";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Modal } from "@/components/ui/modal";

const PRACTICE_AREAS = [
  "Civil & Property",
  "Criminal & Bail",
  "Corporate & Startups",
  "Cheque Bounce (138 NI)",
  "Family & Matrimonial",
  "Consumer & Cyber",
  "Trials & Disputes",
  "Labour & Employment",
];

function validatePasswordRule(password: string): string | null {
  if (password.length < 8) {
    return "Password must be at least 8 characters long.";
  }
  if (!/[A-Za-z]/.test(password) || !/\d/.test(password)) {
    return "Password must include at least one letter and one number.";
  }
  return null;
}

function getSafeRedirectTarget(fromParam: string | null): string {
  if (fromParam && fromParam.startsWith("/dashboard")) {
    return fromParam;
  }
  return "/dashboard";
}

export function AuthPortal({ initialMode }: { initialMode: "login" | "signup" }) {
  const router = useRouter();
  const searchParams = useSearchParams();
  const redirectTarget = getSafeRedirectTarget(searchParams.get("from"));

  const {
    loginCitizen,
    loginAdvocate,
    loginWithEmail,
    registerCitizen,
    registerAdvocate,
    completeOnboarding,
  } = useAuth();

  // Top-level auth flow: 'login' (existing accounts) vs 'signup' (create new account)
  const [authMode, setAuthMode] = useState<"login" | "signup">(initialMode);
  // Role selector: 'citizen' (Normal Citizen) vs 'advocate' (Advocate)
  const [activeRole, setActiveRole] = useState<"citizen" | "advocate">("citizen");

  // Login sub-methods
  const [citizenLoginMethod, setCitizenLoginMethod] = useState<"password" | "otp">("password");
  const [advocateLoginMethod, setAdvocateLoginMethod] = useState<"password" | "otp">("password");

  // Shared Login email/password state
  const [loginEmail, setLoginEmail] = useState("");
  const [loginPassword, setLoginPassword] = useState("");

  // Shared feedback & modal state
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(false);
  const [termsOpen, setTermsOpen] = useState(false);

  // Citizen OTP Login & Onboarding state
  const [citizenStage, setCitizenStage] = useState<"phone" | "otp" | "onboarding">("phone");
  const [phone, setPhone] = useState("");
  const [digits, setDigits] = useState<string[]>(["", "", "", "", "", ""]);
  const [seconds, setSeconds] = useState(30);
  const digitRefs = useRef<Array<HTMLInputElement | null>>([]);

  const [onboardingStep, setOnboardingStep] = useState(0);
  const [selectedLanguage, setSelectedLanguage] = useState<Language>("en");
  const [readDisclaimer, setReadDisclaimer] = useState(false);
  const [consents, setConsents] = useState({
    dpdp: false,
    information: false,
  });

  // Advocate OTP Login state
  const [barEnrolmentLogin, setBarEnrolmentLogin] = useState("");
  const [advocatePhoneLogin, setAdvocatePhoneLogin] = useState("");
  const [advocateOtpStep, setAdvocateOtpStep] = useState(false);
  const [advocateDigits, setAdvocateDigits] = useState<string[]>(["", "", "", "", "", ""]);
  const advocateDigitRefs = useRef<Array<HTMLInputElement | null>>([]);

  // Sign Up: Citizen Registration fields
  const [signupFullName, setSignupFullName] = useState("");
  const [signupEmail, setSignupEmail] = useState("");
  const [signupPhone, setSignupPhone] = useState("");
  const [signupLanguage, setSignupLanguage] = useState<Language>("en");
  const [signupPassword, setSignupPassword] = useState("");
  const [signupConfirmPassword, setSignupConfirmPassword] = useState("");
  const [signupAcceptedTerms, setSignupAcceptedTerms] = useState(false);

  // Sign Up: Additional Advocate fields
  const [advBarCouncilId, setAdvBarCouncilId] = useState("");
  const [advBarCouncilName, setAdvBarCouncilName] = useState("");
  const [advPracticeYears, setAdvPracticeYears] = useState("3");
  const [advPrimaryPractice, setAdvPrimaryPractice] = useState(PRACTICE_AREAS[0]);
  const [advCity, setAdvCity] = useState("");
  const [advState, setAdvState] = useState("");
  const [advPincode, setAdvPincode] = useState("");

  useEffect(() => {
    if (citizenStage !== "otp" && !advocateOtpStep) return;
    if (seconds <= 0) return;
    const timer = setTimeout(() => setSeconds((s) => s - 1), 1000);
    return () => clearTimeout(timer);
  }, [seconds, citizenStage, advocateOtpStep]);

  const switchMode = (nextMode: "login" | "signup") => {
    setAuthMode(nextMode);
    setError("");
    setCitizenStage("phone");
    setAdvocateOtpStep(false);
  };

  const handleEmailLoginSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setError("");
    if (!loginEmail.trim() || !loginPassword) {
      setError("Please provide both email address and password.");
      return;
    }
    setLoading(true);
    try {
      await loginWithEmail(loginEmail, loginPassword);
      router.push(redirectTarget);
    } catch (err: unknown) {
      setError(err instanceof Error ? err.message : "Authentication failed. Check your credentials.");
    } finally {
      setLoading(false);
    }
  };

  const handlePhoneSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    setError("");
    const clean = phone.replace(/\D/g, "");
    if (clean.length < 10) {
      setError("Please enter a valid 10-digit Indian mobile number.");
      return;
    }
    setLoading(true);
    setTimeout(() => {
      setLoading(false);
      setSeconds(30);
      setDigits(["", "", "", "", "", ""]);
      setCitizenStage("otp");
      setTimeout(() => digitRefs.current[0]?.focus(), 100);
    }, 300);
  };

  const handleOtpDigit = (index: number, val: string) => {
    const clean = val.replace(/\D/g, "");
    if (!clean) {
      const next = [...digits];
      next[index] = "";
      setDigits(next);
      return;
    }

    if (clean.length > 1) {
      const pasteDigits = clean.slice(0, 6).split("");
      const next = [...digits];
      pasteDigits.forEach((d, i) => (next[i] = d));
      setDigits(next);
      const targetFocus = Math.min(pasteDigits.length, 5);
      digitRefs.current[targetFocus]?.focus();
      return;
    }

    const next = [...digits];
    next[index] = clean;
    setDigits(next);
    if (index < 5 && clean) {
      digitRefs.current[index + 1]?.focus();
    }
  };

  const handleOtpKeyDown = (index: number, e: React.KeyboardEvent<HTMLInputElement>) => {
    if (e.key === "Backspace" && !digits[index] && index > 0) {
      digitRefs.current[index - 1]?.focus();
    }
  };

  const handleOtpSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setError("");
    const otpValue = digits.join("");
    if (otpValue.length !== 6) {
      setError("Please enter the complete 6-digit verification code.");
      return;
    }

    setLoading(true);
    try {
      await loginCitizen(phone || "98450 12345", otpValue);
      const previouslyOnboarded =
        typeof window !== "undefined" && localStorage.getItem("nyaysetu_onboarded") === "true";
      if (previouslyOnboarded) {
        router.push(redirectTarget);
      } else {
        setCitizenStage("onboarding");
      }
    } catch (err: unknown) {
      setError(err instanceof Error ? err.message : "Failed to verify OTP.");
    } finally {
      setLoading(false);
    }
  };

  const handleAdvocateOtpStart = (e: React.FormEvent) => {
    e.preventDefault();
    setError("");
    if (!barEnrolmentLogin.trim()) {
      setError("Please enter your State Bar Council Enrolment Number.");
      return;
    }
    const clean = advocatePhoneLogin.replace(/\D/g, "");
    if (clean.length < 10) {
      setError("Please enter your registered 10-digit mobile number.");
      return;
    }
    setLoading(true);
    setTimeout(() => {
      setLoading(false);
      setAdvocateOtpStep(true);
      setSeconds(30);
      setTimeout(() => advocateDigitRefs.current[0]?.focus(), 100);
    }, 300);
  };

  const handleAdvocateOtpSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setError("");
    const otp = advocateDigits.join("");
    if (otp.length !== 6) {
      setError("Please enter the complete 6-digit code.");
      return;
    }
    setLoading(true);
    try {
      await loginAdvocate(barEnrolmentLogin, advocatePhoneLogin, otp);
      router.push(redirectTarget);
    } catch (err: unknown) {
      setError(err instanceof Error ? err.message : "Failed to verify advocate credentials.");
    } finally {
      setLoading(false);
    }
  };

  const finishCitizenOnboarding = () => {
    completeOnboarding(selectedLanguage);
    router.push(redirectTarget);
  };

  const handleSignupSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setError("");

    if (signupFullName.trim().length < 2) {
      setError("Please enter your full name (minimum 2 characters).");
      return;
    }
    if (!signupEmail.trim()) {
      setError("Please enter a valid email address.");
      return;
    }
    const phoneDigits = signupPhone.replace(/\D/g, "");
    if (phoneDigits.length < 10) {
      setError("Please enter a valid 10-digit Indian mobile number.");
      return;
    }
    const pwdIssue = validatePasswordRule(signupPassword);
    if (pwdIssue) {
      setError(pwdIssue);
      return;
    }
    if (signupPassword !== signupConfirmPassword) {
      setError("Passwords do not match.");
      return;
    }
    if (!signupAcceptedTerms) {
      setError("Please acknowledge the DPDP Act 2023 privacy terms before creating an account.");
      return;
    }

    if (activeRole === "advocate") {
      if (advBarCouncilId.trim().length < 3 || advBarCouncilName.trim().length < 3) {
        setError("Advocate accounts require your State Bar Council Enrolment ID and Bar Council Name.");
        return;
      }
      if (advCity.trim().length < 2 || advState.trim().length < 2) {
        setError("Please enter your primary practice city and state.");
        return;
      }
    }

    setLoading(true);
    try {
      if (activeRole === "citizen") {
        await registerCitizen({
          fullName: signupFullName,
          email: signupEmail,
          phone: signupPhone,
          password: signupPassword,
          preferredLanguage: signupLanguage,
        });
      } else {
        await registerAdvocate({
          fullName: signupFullName,
          email: signupEmail,
          phone: signupPhone,
          password: signupPassword,
          barCouncilId: advBarCouncilId,
          barCouncilName: advBarCouncilName,
          inPracticeYears: Math.max(0, Number.parseInt(advPracticeYears, 10) || 0),
          primaryPractice: advPrimaryPractice,
          city: advCity,
          state: advState,
          pincode: advPincode,
          preferredLanguage: signupLanguage,
        });
      }
      router.push(redirectTarget);
    } catch (err: unknown) {
      setError(
        err instanceof Error
          ? err.message
          : "Could not complete registration. Ensure the backend server is running and try again.",
      );
    } finally {
      setLoading(false);
    }
  };

  const inOnboarding = authMode === "login" && activeRole === "citizen" && citizenStage === "onboarding";

  return (
    <div className="min-h-screen bg-[#f4efe6] text-[#2a1c12] flex flex-col justify-between selection:bg-[#2a1c12] selection:text-[#fffaf2]">
      {/* Top Header Bar */}
      <header className="w-full border-b border-[#e2d5c1] bg-[#f4efe6]/90 backdrop-blur-md sticky top-0 z-30">
        <div className="mx-auto flex max-w-[1280px] items-center justify-between px-6 lg:px-12 h-18">
          <Logo size="md" href="/" />

          <div className="flex items-center gap-4">
            <Link
              href={authMode === "login" ? "/signup" : "/login"}
              className="text-xs font-sans uppercase tracking-[0.12em] font-semibold text-[#9a6a35] hover:text-[#2a1c12] transition-colors"
            >
              {authMode === "login" ? "Create Account (Sign Up)" : "Existing User? Login"}
            </Link>
            <span className="text-[#e2d5c1]" aria-hidden="true">|</span>
            <Link
              href="/"
              className="inline-flex items-center gap-1.5 text-xs font-sans uppercase tracking-[0.12em] font-medium text-[#5b4a3b] hover:text-[#2a1c12] transition-colors"
            >
              <ArrowLeft className="size-3.5" />
              <span>Back to Home</span>
            </Link>
          </div>
        </div>
      </header>

      {/* Main Centered Content */}
      <main className="flex-1 flex items-center justify-center py-10 px-4 sm:px-6 lg:px-8">
        <div className="w-full max-w-[540px]">
          <div className="rounded-[2px] border border-[#e2d5c1] bg-[#fffaf2] p-7 sm:p-10 shadow-[0_8px_30px_rgba(42,28,18,0.06)] transition-all">
            {/* Separate Login vs Sign Up Mode Switcher */}
            {!inOnboarding && (
              <div className="mb-5 grid grid-cols-2 gap-2 border-b border-[#e2d5c1] pb-5">
                <button
                  type="button"
                  onClick={() => switchMode("login")}
                  className={`flex items-center justify-center gap-2 py-2.5 px-3 text-xs font-sans uppercase tracking-[0.12em] font-semibold transition cursor-pointer rounded-[2px] border ${
                    authMode === "login"
                      ? "border-[#9a6a35] bg-[#f4ecdf] text-[#2a1c12]"
                      : "border-[#e2d5c1] bg-[#fffaf2] text-[#5b4a3b] hover:border-[#cfbe9e]"
                  }`}
                >
                  <LogIn className="size-3.5 text-[#9a6a35]" />
                  <span>Login (Sign In)</span>
                </button>
                <button
                  type="button"
                  onClick={() => switchMode("signup")}
                  className={`flex items-center justify-center gap-2 py-2.5 px-3 text-xs font-sans uppercase tracking-[0.12em] font-semibold transition cursor-pointer rounded-[2px] border ${
                    authMode === "signup"
                      ? "border-[#9a6a35] bg-[#f4ecdf] text-[#2a1c12]"
                      : "border-[#e2d5c1] bg-[#fffaf2] text-[#5b4a3b] hover:border-[#cfbe9e]"
                  }`}
                >
                  <UserPlus className="size-3.5 text-[#9a6a35]" />
                  <span>Sign Up (Register)</span>
                </button>
              </div>
            )}

            {/* Account Type Selector: Citizen vs Advocate */}
            {!inOnboarding && (
              <div className="mb-6 grid grid-cols-2 gap-1 border border-[#e2d5c1] bg-[#ebe1d1]/50 p-1 rounded-[2px]">
                <button
                  type="button"
                  onClick={() => {
                    setActiveRole("citizen");
                    setError("");
                  }}
                  className={`flex items-center justify-center gap-2 py-2 px-3 text-xs font-sans uppercase tracking-[0.12em] font-medium transition cursor-pointer rounded-[2px] ${
                    activeRole === "citizen"
                      ? "bg-[#2a1c12] text-[#fffaf2] shadow-xs"
                      : "text-[#5b4a3b] hover:text-[#2a1c12]"
                  }`}
                >
                  <User className="size-3.5" />
                  <span>Citizen · नागरिक</span>
                </button>
                <button
                  type="button"
                  onClick={() => {
                    setActiveRole("advocate");
                    setError("");
                  }}
                  className={`flex items-center justify-center gap-2 py-2 px-3 text-xs font-sans uppercase tracking-[0.12em] font-medium transition cursor-pointer rounded-[2px] ${
                    activeRole === "advocate"
                      ? "bg-[#2a1c12] text-[#fffaf2] shadow-xs"
                      : "text-[#5b4a3b] hover:text-[#2a1c12]"
                  }`}
                >
                  <Briefcase className="size-3.5" />
                  <span>Advocate · अधिवक्ता</span>
                </button>
              </div>
            )}

            {/* ============================ */}
            {/* SIGN UP / CREATE ACCOUNT VIEW */}
            {/* ============================ */}
            {authMode === "signup" && (
              <div>
                <div className="space-y-1.5 mb-5">
                  <Badge variant="stamp">
                    {activeRole === "citizen" ? "New Citizen Registration" : "New Advocate Registration"}
                  </Badge>
                  <h1 className="font-serif text-[26px] sm:text-[30px] font-normal tracking-tight text-[#2a1c12] leading-tight">
                    {activeRole === "citizen"
                      ? "Create a Citizen Account"
                      : "Register as an Advocate"}
                  </h1>
                  <p className="text-xs sm:text-[13.5px] text-[#5b4a3b] leading-relaxed">
                    {activeRole === "citizen"
                      ? "Your account is saved securely in NyaySetu and mirrored to Firebase under the citizens collection."
                      : "Your advocate credentials and Bar Council details are saved in the advocates collection in Firebase."}
                  </p>
                </div>

                <form onSubmit={handleSignupSubmit} className="space-y-4">
                  <div className="space-y-1.5">
                    <label
                      htmlFor="signup-name"
                      className="block text-xs font-sans uppercase tracking-[0.12em] font-medium text-[#5b4a3b]"
                    >
                      Full Legal Name
                    </label>
                    <input
                      id="signup-name"
                      type="text"
                      placeholder={activeRole === "citizen" ? "Aarav Sharma" : "Adv. Meera Nair"}
                      value={signupFullName}
                      onChange={(e) => setSignupFullName(e.target.value)}
                      className="flex h-10.5 w-full rounded-[2px] border border-[#e2d5c1] bg-[#fffaf2] px-3.5 py-2 text-sm text-[#2a1c12] placeholder:text-[#85725f]/60 focus:border-[#9a6a35] focus:outline-none focus:ring-1 focus:ring-[#9a6a35]"
                      required
                    />
                  </div>

                  <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
                    <div className="space-y-1.5">
                      <label
                        htmlFor="signup-email"
                        className="block text-xs font-sans uppercase tracking-[0.12em] font-medium text-[#5b4a3b]"
                      >
                        Email Address
                      </label>
                      <input
                        id="signup-email"
                        type="email"
                        autoComplete="email"
                        placeholder={
                          activeRole === "citizen" ? "aarav@example.com" : "advocate@chambers.in"
                        }
                        value={signupEmail}
                        onChange={(e) => setSignupEmail(e.target.value)}
                        className="flex h-10.5 w-full rounded-[2px] border border-[#e2d5c1] bg-[#fffaf2] px-3.5 py-2 text-sm text-[#2a1c12] placeholder:text-[#85725f]/60 focus:border-[#9a6a35] focus:outline-none focus:ring-1 focus:ring-[#9a6a35]"
                        required
                      />
                    </div>

                    <div className="space-y-1.5">
                      <label
                        htmlFor="signup-phone"
                        className="block text-xs font-sans uppercase tracking-[0.12em] font-medium text-[#5b4a3b]"
                      >
                        Mobile Number (+91)
                      </label>
                      <div className="relative">
                        <span className="absolute inset-y-0 left-0 flex items-center pl-3 text-xs font-semibold text-[#5b4a3b] font-mono">
                          +91
                        </span>
                        <input
                          id="signup-phone"
                          type="tel"
                          inputMode="numeric"
                          placeholder="98450 12345"
                          value={signupPhone}
                          onChange={(e) =>
                            setSignupPhone(e.target.value.replace(/[^\d\s]/g, "").slice(0, 12))
                          }
                          className="flex h-10.5 w-full rounded-[2px] border border-[#e2d5c1] bg-[#fffaf2] pl-11 pr-3 py-2 text-sm text-[#2a1c12] placeholder:text-[#85725f]/60 focus:border-[#9a6a35] focus:outline-none focus:ring-1 focus:ring-[#9a6a35]"
                          required
                        />
                      </div>
                    </div>
                  </div>

                  {activeRole === "advocate" && (
                    <div className="space-y-3 rounded-[2px] border border-[#e2d5c1] bg-[#f4efe6]/60 p-4">
                      <p className="text-[11px] font-sans uppercase tracking-[0.12em] font-semibold text-[#9a6a35]">
                        State Bar Council Details
                      </p>

                      <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
                        <div className="space-y-1.5">
                          <label
                            htmlFor="adv-bar-id"
                            className="block text-xs font-sans uppercase tracking-[0.1em] font-medium text-[#5b4a3b]"
                          >
                            Bar Council Enrolment ID
                          </label>
                          <input
                            id="adv-bar-id"
                            type="text"
                            placeholder="KAR/1482/2018"
                            value={advBarCouncilId}
                            onChange={(e) => setAdvBarCouncilId(e.target.value.toUpperCase())}
                            className="flex h-10 w-full rounded-[2px] border border-[#e2d5c1] bg-[#fffaf2] px-3 py-2 text-sm font-mono text-[#2a1c12] placeholder:text-[#85725f]/60 focus:border-[#9a6a35] focus:outline-none focus:ring-1 focus:ring-[#9a6a35]"
                            required
                          />
                        </div>

                        <div className="space-y-1.5">
                          <label
                            htmlFor="adv-years"
                            className="block text-xs font-sans uppercase tracking-[0.1em] font-medium text-[#5b4a3b]"
                          >
                            Years in Practice
                          </label>
                          <input
                            id="adv-years"
                            type="number"
                            min={0}
                            max={75}
                            value={advPracticeYears}
                            onChange={(e) => setAdvPracticeYears(e.target.value)}
                            className="flex h-10 w-full rounded-[2px] border border-[#e2d5c1] bg-[#fffaf2] px-3 py-2 text-sm text-[#2a1c12] focus:border-[#9a6a35] focus:outline-none focus:ring-1 focus:ring-[#9a6a35]"
                            required
                          />
                        </div>
                      </div>

                      <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
                        <div className="space-y-1.5">
                          <label
                            htmlFor="adv-bar-name"
                            className="block text-xs font-sans uppercase tracking-[0.1em] font-medium text-[#5b4a3b]"
                          >
                            State Bar Council Name
                          </label>
                          <input
                            id="adv-bar-name"
                            type="text"
                            placeholder="Bar Council of Karnataka"
                            value={advBarCouncilName}
                            onChange={(e) => setAdvBarCouncilName(e.target.value)}
                            className="flex h-10 w-full rounded-[2px] border border-[#e2d5c1] bg-[#fffaf2] px-3 py-2 text-sm text-[#2a1c12] placeholder:text-[#85725f]/60 focus:border-[#9a6a35] focus:outline-none focus:ring-1 focus:ring-[#9a6a35]"
                            required
                          />
                        </div>

                        <div className="space-y-1.5">
                          <label
                            htmlFor="adv-practice"
                            className="block text-xs font-sans uppercase tracking-[0.1em] font-medium text-[#5b4a3b]"
                          >
                            Primary Practice Area
                          </label>
                          <select
                            id="adv-practice"
                            value={advPrimaryPractice}
                            onChange={(e) => setAdvPrimaryPractice(e.target.value)}
                            className="flex h-10 w-full rounded-[2px] border border-[#e2d5c1] bg-[#fffaf2] px-3 py-2 text-sm text-[#2a1c12] focus:border-[#9a6a35] focus:outline-none focus:ring-1 focus:ring-[#9a6a35]"
                          >
                            {PRACTICE_AREAS.map((area) => (
                              <option key={area} value={area}>
                                {area}
                              </option>
                            ))}
                          </select>
                        </div>
                      </div>

                      <div className="grid grid-cols-1 sm:grid-cols-3 gap-3">
                        <div className="space-y-1.5">
                          <label
                            htmlFor="adv-city"
                            className="block text-xs font-sans uppercase tracking-[0.1em] font-medium text-[#5b4a3b]"
                          >
                            City
                          </label>
                          <input
                            id="adv-city"
                            type="text"
                            placeholder="Bengaluru"
                            value={advCity}
                            onChange={(e) => setAdvCity(e.target.value)}
                            className="flex h-10 w-full rounded-[2px] border border-[#e2d5c1] bg-[#fffaf2] px-3 py-2 text-sm text-[#2a1c12] placeholder:text-[#85725f]/60 focus:border-[#9a6a35] focus:outline-none focus:ring-1 focus:ring-[#9a6a35]"
                            required
                          />
                        </div>
                        <div className="space-y-1.5">
                          <label
                            htmlFor="adv-state"
                            className="block text-xs font-sans uppercase tracking-[0.1em] font-medium text-[#5b4a3b]"
                          >
                            State
                          </label>
                          <input
                            id="adv-state"
                            type="text"
                            placeholder="Karnataka"
                            value={advState}
                            onChange={(e) => setAdvState(e.target.value)}
                            className="flex h-10 w-full rounded-[2px] border border-[#e2d5c1] bg-[#fffaf2] px-3 py-2 text-sm text-[#2a1c12] placeholder:text-[#85725f]/60 focus:border-[#9a6a35] focus:outline-none focus:ring-1 focus:ring-[#9a6a35]"
                            required
                          />
                        </div>
                        <div className="space-y-1.5">
                          <label
                            htmlFor="adv-pincode"
                            className="block text-xs font-sans uppercase tracking-[0.1em] font-medium text-[#5b4a3b]"
                          >
                            Pincode
                          </label>
                          <input
                            id="adv-pincode"
                            type="text"
                            inputMode="numeric"
                            placeholder="560001"
                            value={advPincode}
                            onChange={(e) => setAdvPincode(e.target.value.replace(/\D/g, "").slice(0, 6))}
                            className="flex h-10 w-full rounded-[2px] border border-[#e2d5c1] bg-[#fffaf2] px-3 py-2 text-sm text-[#2a1c12] placeholder:text-[#85725f]/60 focus:border-[#9a6a35] focus:outline-none focus:ring-1 focus:ring-[#9a6a35]"
                          />
                        </div>
                      </div>
                    </div>
                  )}

                  <div className="space-y-1.5">
                    <label
                      htmlFor="signup-language"
                      className="block text-xs font-sans uppercase tracking-[0.12em] font-medium text-[#5b4a3b]"
                    >
                      Preferred Language
                    </label>
                    <select
                      id="signup-language"
                      value={signupLanguage}
                      onChange={(e) => setSignupLanguage(e.target.value as Language)}
                      className="flex h-10.5 w-full rounded-[2px] border border-[#e2d5c1] bg-[#fffaf2] px-3.5 py-2 text-sm text-[#2a1c12] focus:border-[#9a6a35] focus:outline-none focus:ring-1 focus:ring-[#9a6a35]"
                    >
                      <option value="en">English</option>
                      <option value="hi">हिन्दी (Hindi)</option>
                      <option value="kn">ಕನ್ನಡ (Kannada)</option>
                    </select>
                  </div>

                  <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
                    <div className="space-y-1.5">
                      <label
                        htmlFor="signup-password"
                        className="block text-xs font-sans uppercase tracking-[0.12em] font-medium text-[#5b4a3b]"
                      >
                        Password
                      </label>
                      <input
                        id="signup-password"
                        type="password"
                        autoComplete="new-password"
                        placeholder="Min 8 chars, letters & number"
                        value={signupPassword}
                        onChange={(e) => setSignupPassword(e.target.value)}
                        className="flex h-10.5 w-full rounded-[2px] border border-[#e2d5c1] bg-[#fffaf2] px-3.5 py-2 text-sm text-[#2a1c12] placeholder:text-[#85725f]/60 focus:border-[#9a6a35] focus:outline-none focus:ring-1 focus:ring-[#9a6a35]"
                        required
                      />
                    </div>

                    <div className="space-y-1.5">
                      <label
                        htmlFor="signup-confirm-password"
                        className="block text-xs font-sans uppercase tracking-[0.12em] font-medium text-[#5b4a3b]"
                      >
                        Confirm Password
                      </label>
                      <input
                        id="signup-confirm-password"
                        type="password"
                        autoComplete="new-password"
                        placeholder="Repeat password"
                        value={signupConfirmPassword}
                        onChange={(e) => setSignupConfirmPassword(e.target.value)}
                        className="flex h-10.5 w-full rounded-[2px] border border-[#e2d5c1] bg-[#fffaf2] px-3.5 py-2 text-sm text-[#2a1c12] placeholder:text-[#85725f]/60 focus:border-[#9a6a35] focus:outline-none focus:ring-1 focus:ring-[#9a6a35]"
                        required
                      />
                    </div>
                  </div>

                  <label className="flex items-start gap-2.5 rounded-[2px] border border-[#e2d5c1] bg-[#f4efe6]/40 p-3 cursor-pointer">
                    <input
                      type="checkbox"
                      checked={signupAcceptedTerms}
                      onChange={(e) => setSignupAcceptedTerms(e.target.checked)}
                      className="mt-0.5 size-4 rounded-[2px] border-[#e2d5c1] accent-[#9a6a35]"
                    />
                    <span className="text-xs leading-relaxed text-[#5b4a3b]">
                      I agree to NyaySetu&apos;s DPDP Act, 2023 processing terms and acknowledge that preliminary AI legal guidance does not create an advocate–client relationship.{" "}
                      <button
                        type="button"
                        onClick={() => setTermsOpen(true)}
                        className="text-[#9a6a35] underline underline-offset-2 hover:text-[#2a1c12] cursor-pointer"
                      >
                        Read Terms
                      </button>
                    </span>
                  </label>

                  {error && (
                    <div className="rounded-[2px] border border-[#c0392b]/30 bg-[#fdf2f0] p-3 text-xs text-[#c0392b] font-medium">
                      {error}
                    </div>
                  )}

                  <Button
                    type="submit"
                    variant="compound"
                    size="md"
                    fullWidth
                    isLoading={loading}
                  >
                    {activeRole === "citizen"
                      ? "Create Citizen Account"
                      : "Register Advocate Account"}
                  </Button>

                  <p className="text-center text-xs text-[#5b4a3b] pt-1">
                    Already have an account?{" "}
                    <button
                      type="button"
                      onClick={() => switchMode("login")}
                      className="font-semibold text-[#9a6a35] hover:underline cursor-pointer"
                    >
                      Login here
                    </button>
                  </p>
                </form>
              </div>
            )}

            {/* ============================ */}
            {/* LOGIN (SIGN IN) — CITIZEN    */}
            {/* ============================ */}
            {authMode === "login" && activeRole === "citizen" && (
              <>
                {citizenStage === "phone" && (
                  <div>
                    <div className="space-y-1.5 mb-5">
                      <Badge variant="stamp">Citizen Login</Badge>
                      <h1 className="font-serif text-[26px] sm:text-[30px] font-normal tracking-tight text-[#2a1c12] leading-tight">
                        Login to Citizen Portal
                      </h1>
                      <p className="text-xs sm:text-[13.5px] text-[#5b4a3b] leading-relaxed">
                        Sign in to access AI preliminary case assessments, verified advocate matches, and your matter ledger.
                      </p>
                    </div>

                    <div className="flex border-b border-[#e2d5c1] mb-5">
                      <button
                        type="button"
                        onClick={() => {
                          setCitizenLoginMethod("password");
                          setError("");
                        }}
                        className={`pb-2.5 text-xs font-sans uppercase tracking-[0.12em] font-medium transition cursor-pointer mr-6 border-b-2 ${
                          citizenLoginMethod === "password"
                            ? "border-[#9a6a35] text-[#2a1c12]"
                            : "border-transparent text-[#85725f] hover:text-[#2a1c12]"
                        }`}
                      >
                        Email & Password
                      </button>
                      <button
                        type="button"
                        onClick={() => {
                          setCitizenLoginMethod("otp");
                          setError("");
                        }}
                        className={`pb-2.5 text-xs font-sans uppercase tracking-[0.12em] font-medium transition cursor-pointer border-b-2 ${
                          citizenLoginMethod === "otp"
                            ? "border-[#9a6a35] text-[#2a1c12]"
                            : "border-transparent text-[#85725f] hover:text-[#2a1c12]"
                        }`}
                      >
                        Mobile OTP
                      </button>
                    </div>

                    {citizenLoginMethod === "password" ? (
                      <form onSubmit={handleEmailLoginSubmit} className="space-y-4">
                        <div className="space-y-1.5">
                          <label
                            htmlFor="citizen-login-email"
                            className="block text-xs font-sans uppercase tracking-[0.12em] font-medium text-[#5b4a3b]"
                          >
                            Email Address
                          </label>
                          <input
                            id="citizen-login-email"
                            type="email"
                            autoComplete="email"
                            placeholder="citizen@nyaysetu.in"
                            value={loginEmail}
                            onChange={(e) => setLoginEmail(e.target.value)}
                            className="flex h-11 w-full rounded-[2px] border border-[#e2d5c1] bg-[#fffaf2] px-3.5 py-2 text-sm text-[#2a1c12] placeholder:text-[#85725f]/60 transition-colors focus:border-[#9a6a35] focus:outline-none focus:ring-1 focus:ring-[#9a6a35]"
                            required
                          />
                        </div>

                        <div className="space-y-1.5">
                          <label
                            htmlFor="citizen-login-password"
                            className="block text-xs font-sans uppercase tracking-[0.12em] font-medium text-[#5b4a3b]"
                          >
                            Password
                          </label>
                          <input
                            id="citizen-login-password"
                            type="password"
                            autoComplete="current-password"
                            placeholder="••••••••••••"
                            value={loginPassword}
                            onChange={(e) => setLoginPassword(e.target.value)}
                            className="flex h-11 w-full rounded-[2px] border border-[#e2d5c1] bg-[#fffaf2] px-3.5 py-2 text-sm text-[#2a1c12] placeholder:text-[#85725f]/60 transition-colors focus:border-[#9a6a35] focus:outline-none focus:ring-1 focus:ring-[#9a6a35]"
                            required
                          />
                        </div>

                        {error && (
                          <div className="rounded-[2px] border border-[#c0392b]/30 bg-[#fdf2f0] p-3 text-xs text-[#c0392b] font-medium">
                            {error}
                          </div>
                        )}

                        <Button
                          type="submit"
                          variant="compound"
                          size="md"
                          fullWidth
                          isLoading={loading}
                        >
                          Login as Citizen
                        </Button>

                        <div className="flex items-center justify-between pt-1">
                          <button
                            type="button"
                            onClick={() => {
                              setLoginEmail("citizen@nyaysetu.in");
                              setLoginPassword("CitizenPassword2026");
                              setError("");
                            }}
                            className="text-[11px] text-[#9a6a35] hover:underline cursor-pointer"
                          >
                            Quick-Fill Demo Citizen
                          </button>
                          <button
                            type="button"
                            onClick={() => switchMode("signup")}
                            className="text-[11px] font-semibold text-[#2a1c12] hover:text-[#9a6a35] cursor-pointer"
                          >
                            New citizen? Sign Up →
                          </button>
                        </div>
                      </form>
                    ) : (
                      <form onSubmit={handlePhoneSubmit} className="space-y-4">
                        <div className="space-y-1.5">
                          <label
                            htmlFor="phone"
                            className="block text-xs font-sans uppercase tracking-[0.12em] font-medium text-[#5b4a3b]"
                          >
                            Indian Mobile Number
                          </label>
                          <div className="relative">
                            <span className="absolute inset-y-0 left-0 flex items-center pl-3.5 text-sm font-semibold text-[#5b4a3b] font-mono">
                              +91
                            </span>
                            <input
                              id="phone"
                              inputMode="numeric"
                              autoComplete="tel"
                              placeholder="98450 12345"
                              value={phone}
                              onChange={(e) =>
                                setPhone(e.target.value.replace(/[^\d\s]/g, "").slice(0, 12))
                              }
                              className="flex h-11 w-full rounded-[2px] border border-[#e2d5c1] bg-[#fffaf2] pl-12 pr-4 py-2 text-sm text-[#2a1c12] placeholder:text-[#85725f]/60 transition-colors focus:border-[#9a6a35] focus:outline-none focus:ring-1 focus:ring-[#9a6a35]"
                            />
                          </div>
                          <p className="text-[11px] text-[#85725f]">
                            Demo mode: enter any 10-digit number and OTP{" "}
                            <strong className="font-mono text-[#2a1c12]">{DEMO_OTP}</strong>.
                          </p>
                        </div>

                        {error && (
                          <div className="rounded-[2px] border border-[#c0392b]/30 bg-[#fdf2f0] p-3 text-xs text-[#c0392b] font-medium">
                            {error}
                          </div>
                        )}

                        <Button
                          type="submit"
                          variant="compound"
                          size="md"
                          fullWidth
                          isLoading={loading}
                        >
                          Continue with Mobile OTP
                        </Button>
                      </form>
                    )}

                    <div className="mt-5 pt-4 border-t border-[#e2d5c1] flex items-center justify-between text-[11px] text-[#85725f]">
                      <span className="flex items-center gap-1.5">
                        <Lock className="size-3 text-[#9a6a35]" aria-hidden="true" />
                        <span>DPDP Act, 2023 Compliant</span>
                      </span>
                      <button
                        type="button"
                        onClick={() => setTermsOpen(true)}
                        className="hover:text-[#2a1c12] underline underline-offset-4 transition-colors cursor-pointer"
                      >
                        Platform Terms & Privacy
                      </button>
                    </div>
                  </div>
                )}

                {citizenStage === "otp" && (
                  <div>
                    <button
                      type="button"
                      onClick={() => setCitizenStage("phone")}
                      className="mb-5 inline-flex items-center gap-1.5 text-xs font-sans uppercase tracking-[0.12em] font-medium text-[#5b4a3b] hover:text-[#2a1c12] transition-colors cursor-pointer"
                    >
                      <ArrowLeft className="size-3.5" />
                      <span>Change Mobile Number</span>
                    </button>

                    <div className="space-y-1.5 mb-6">
                      <Badge variant="stamp">Identity Verification</Badge>
                      <h1 className="font-serif text-[28px] sm:text-[32px] font-normal tracking-tight text-[#2a1c12] leading-tight">
                        Enter One-Time Password
                      </h1>
                      <p className="text-xs sm:text-[13.5px] text-[#5b4a3b] leading-relaxed">
                        We sent a 6-digit authentication code to{" "}
                        <strong className="font-mono text-[#2a1c12]">
                          +91 {phone || "98450 12345"}
                        </strong>
                        .
                      </p>
                    </div>

                    <form onSubmit={handleOtpSubmit} className="space-y-5">
                      <div className="flex justify-between gap-2" role="group" aria-label="One-time password">
                        {digits.map((digit, i) => (
                          <input
                            key={i}
                            ref={(el) => {
                              digitRefs.current[i] = el;
                            }}
                            value={digit}
                            onChange={(e) => handleOtpDigit(i, e.target.value)}
                            onKeyDown={(e) => handleOtpKeyDown(i, e)}
                            inputMode="numeric"
                            maxLength={1}
                            className="h-12 w-11 sm:w-12 rounded-[2px] border border-[#e2d5c1] bg-[#fffaf2] text-center font-mono text-[20px] font-bold text-[#2a1c12] transition focus:border-[#9a6a35] focus:outline-none focus:ring-1 focus:ring-[#9a6a35]"
                          />
                        ))}
                      </div>

                      {error && (
                        <div className="rounded-[2px] border border-[#c0392b]/30 bg-[#fdf2f0] p-3 text-xs text-[#c0392b] font-medium">
                          {error}
                        </div>
                      )}

                      <Button
                        type="submit"
                        variant="compound"
                        size="md"
                        fullWidth
                        isLoading={loading}
                      >
                        Verify and Enter Portal
                      </Button>

                      <div className="flex items-center justify-between text-xs text-[#5b4a3b] pt-1">
                        <span>Didn&apos;t receive the code?</span>
                        {seconds > 0 ? (
                          <span className="font-mono text-[#85725f]">Resend in {seconds}s</span>
                        ) : (
                          <button
                            type="button"
                            onClick={() => {
                              setSeconds(30);
                              setDigits(["", "", "", "", "", ""]);
                            }}
                            className="inline-flex items-center gap-1 font-semibold text-[#9a6a35] hover:underline cursor-pointer"
                          >
                            <RotateCcw className="size-3" /> Resend Code
                          </button>
                        )}
                      </div>
                    </form>

                    <div className="mt-6 pt-4 border-t border-[#e2d5c1] flex items-center justify-between text-xs text-[#85725f]">
                      <span className="flex items-center gap-1.5">
                        <ShieldCheck className="size-4 text-[#9a6a35]" /> Demo code:
                      </span>
                      <strong className="font-mono text-[#2a1c12]">{DEMO_OTP}</strong>
                    </div>
                  </div>
                )}

                {citizenStage === "onboarding" && (
                  <div>
                    <div className="mb-6 pb-4 border-b border-[#e2d5c1] flex items-center justify-between">
                      <div className="flex items-center gap-1.5" aria-label={`Step ${onboardingStep + 1} of 3`}>
                        {[0, 1, 2].map((i) => (
                          <span
                            key={i}
                            className={`h-1 rounded-[1px] transition-all ${
                              i === onboardingStep
                                ? "w-7 bg-[#9a6a35]"
                                : i < onboardingStep
                                ? "w-2.5 bg-[#2e7d32]"
                                : "w-2.5 bg-[#e2d5c1]"
                            }`}
                          />
                        ))}
                      </div>
                      <span className="text-xs font-sans uppercase tracking-[0.14em] text-[#85725f] font-medium">
                        Step {onboardingStep + 1} of 3
                      </span>
                    </div>

                    {onboardingStep === 0 && (
                      <div className="space-y-5">
                        <div className="space-y-1.5">
                          <Badge variant="stamp">Language Selection</Badge>
                          <h1 className="font-serif text-[26px] sm:text-[30px] font-normal tracking-tight text-[#2a1c12] leading-tight">
                            Choose Your Preferred Language
                          </h1>
                          <p className="text-xs sm:text-[13.5px] text-[#5b4a3b] leading-relaxed">
                            Navigation and legal information adapt to your choice. You may switch at any time.
                          </p>
                        </div>

                        <div className="space-y-2">
                          {[
                            { id: "en", label: "English", sub: "National Court Language" },
                            { id: "hi", label: "हिन्दी", sub: "Hindi" },
                            { id: "kn", label: "ಕನ್ನಡ", sub: "Kannada" },
                          ].map((lang) => (
                            <button
                              key={lang.id}
                              type="button"
                              onClick={() => setSelectedLanguage(lang.id as Language)}
                              className={`flex w-full items-center justify-between p-3.5 border rounded-[2px] transition-all text-left cursor-pointer ${
                                selectedLanguage === lang.id
                                  ? "border-[#2a1c12] bg-[#ebe1d1]/40"
                                  : "border-[#e2d5c1] bg-[#fffaf2] hover:border-[#cfbe9e]"
                              }`}
                            >
                              <div>
                                <span className="block text-sm font-semibold text-[#2a1c12]">{lang.label}</span>
                                <span className="block text-xs text-[#85725f]">{lang.sub}</span>
                              </div>
                              <span
                                className={`grid size-5 place-items-center rounded-[2px] border ${
                                  selectedLanguage === lang.id
                                    ? "border-[#2a1c12] bg-[#2a1c12] text-[#fffaf2]"
                                    : "border-[#e2d5c1]"
                                }`}
                              >
                                {selectedLanguage === lang.id && <Check className="size-3" />}
                              </span>
                            </button>
                          ))}
                        </div>
                      </div>
                    )}

                    {onboardingStep === 1 && (
                      <div className="space-y-5">
                        <div className="space-y-1.5">
                          <Badge variant="stamp">Statutory Disclaimer</Badge>
                          <h1 className="font-serif text-[26px] sm:text-[30px] font-normal tracking-tight text-[#2a1c12] leading-tight">
                            Nature of Platform Services
                          </h1>
                          <p className="text-xs sm:text-[13.5px] text-[#5b4a3b] leading-relaxed">
                            Please review these essential legal boundaries before proceeding.
                          </p>
                        </div>

                        <div className="space-y-3 text-xs text-[#5b4a3b] leading-relaxed">
                          <div className="rounded-[2px] border border-[#e2d5c1] bg-[#ebe1d1]/30 p-3.5 space-y-1">
                            <p className="font-semibold text-[#2a1c12] uppercase tracking-[0.08em] text-[11px]">
                              1. Legal Information, Not Legal Advice
                            </p>
                            <p>
                              NyaySetu provides automated statutory summaries and structured triage. Submitting an intake
                              does not create an advocate-client relationship.
                            </p>
                          </div>
                          <div className="rounded-[2px] border border-[#e2d5c1] bg-[#ebe1d1]/30 p-3.5 space-y-1">
                            <p className="font-semibold text-[#2a1c12] uppercase tracking-[0.08em] text-[11px]">
                              2. Bar Council of India Rule 36 Compliance
                            </p>
                            <p>
                              Advocate listings represent verified directories based on State Bar rolls. Consultations are
                              scheduled solely on citizen initiative without advertising or solicitation.
                            </p>
                          </div>
                        </div>

                        <label className="flex items-start gap-3 rounded-[2px] border border-[#e2d5c1] bg-[#fffaf2] p-3.5 cursor-pointer hover:border-[#cfbe9e]">
                          <input
                            type="checkbox"
                            checked={readDisclaimer}
                            onChange={(e) => setReadDisclaimer(e.target.checked)}
                            className="mt-0.5 size-4 rounded-[2px] border-[#e2d5c1] accent-[#9a6a35]"
                          />
                          <span className="text-xs leading-relaxed text-[#2a1c12] font-medium">
                            I understand that NyaySetu provides legal information and triage, and does not replace qualified advocate representation.
                          </span>
                        </label>
                      </div>
                    )}

                    {onboardingStep === 2 && (
                      <div className="space-y-5">
                        <div className="space-y-1.5">
                          <Badge variant="stamp">Privacy & DPDP Act, 2023</Badge>
                          <h1 className="font-serif text-[26px] sm:text-[30px] font-normal tracking-tight text-[#2a1c12] leading-tight">
                            Data Processing Consent
                          </h1>
                          <p className="text-xs sm:text-[13.5px] text-[#5b4a3b] leading-relaxed">
                            Under the Digital Personal Data Protection Act, you maintain full control of your facts and documents.
                          </p>
                        </div>

                        <div className="space-y-3">
                          <label className="flex items-start gap-3 rounded-[2px] border border-[#e2d5c1] bg-[#fffaf2] p-3.5 cursor-pointer hover:border-[#cfbe9e]">
                            <input
                              type="checkbox"
                              checked={consents.dpdp}
                              onChange={(e) => setConsents({ ...consents, dpdp: e.target.checked })}
                              className="mt-0.5 size-4 rounded-[2px] border-[#e2d5c1] accent-[#9a6a35]"
                            />
                            <div className="text-xs">
                              <span className="block font-semibold text-[#2a1c12]">Consent to Processing Case Facts</span>
                              <span className="block text-[#5b4a3b] mt-0.5 leading-relaxed">
                                Used strictly to compute limitation periods, match jurisdiction, and draft preliminary briefs.
                              </span>
                            </div>
                          </label>

                          <label className="flex items-start gap-3 rounded-[2px] border border-[#e2d5c1] bg-[#fffaf2] p-3.5 cursor-pointer hover:border-[#cfbe9e]">
                            <input
                              type="checkbox"
                              checked={consents.information}
                              onChange={(e) => setConsents({ ...consents, information: e.target.checked })}
                              className="mt-0.5 size-4 rounded-[2px] border-[#e2d5c1] accent-[#9a6a35]"
                            />
                            <div className="text-xs">
                              <span className="block font-semibold text-[#2a1c12]">Accuracy Confirmation</span>
                              <span className="block text-[#5b4a3b] mt-0.5 leading-relaxed">
                                I confirm the information provided is accurate for assessment and timeline computations.
                              </span>
                            </div>
                          </label>
                        </div>
                      </div>
                    )}

                    <div className="mt-7 pt-4 border-t border-[#e2d5c1] flex items-center justify-between gap-3">
                      {onboardingStep > 0 ? (
                        <Button
                          type="button"
                          variant="outline"
                          size="sm"
                          onClick={() => setOnboardingStep((s) => s - 1)}
                        >
                          <ArrowLeft className="size-3.5 mr-1" /> Back
                        </Button>
                      ) : (
                        <div />
                      )}
                      <Button
                        type="button"
                        variant="primary"
                        size="sm"
                        onClick={() => {
                          if (onboardingStep < 2) {
                            setOnboardingStep((s) => s + 1);
                          } else {
                            finishCitizenOnboarding();
                          }
                        }}
                        disabled={
                          (onboardingStep === 1 && !readDisclaimer) ||
                          (onboardingStep === 2 && (!consents.dpdp || !consents.information))
                        }
                      >
                        {onboardingStep === 2 ? "Complete Setup & Enter" : "Proceed"}
                        <ArrowRight className="size-3.5 ml-1" />
                      </Button>
                    </div>
                  </div>
                )}
              </>
            )}

            {/* ============================ */}
            {/* LOGIN (SIGN IN) — ADVOCATE   */}
            {/* ============================ */}
            {authMode === "login" && activeRole === "advocate" && (
              <div>
                <div className="space-y-1.5 mb-5">
                  <Badge variant="stamp">Advocate Login</Badge>
                  <h1 className="font-serif text-[26px] sm:text-[30px] font-normal tracking-tight text-[#2a1c12] leading-tight">
                    Advocate Portal Login
                  </h1>
                  <p className="text-xs sm:text-[13.5px] text-[#5b4a3b] leading-relaxed">
                    Access for advocates enrolled with State Bar Councils across India.
                  </p>
                </div>

                <div className="flex border-b border-[#e2d5c1] mb-5">
                  <button
                    type="button"
                    onClick={() => {
                      setAdvocateLoginMethod("password");
                      setAdvocateOtpStep(false);
                      setError("");
                    }}
                    className={`pb-2.5 text-xs font-sans uppercase tracking-[0.12em] font-medium transition cursor-pointer mr-6 border-b-2 ${
                      advocateLoginMethod === "password"
                        ? "border-[#9a6a35] text-[#2a1c12]"
                        : "border-transparent text-[#85725f] hover:text-[#2a1c12]"
                    }`}
                  >
                    Email & Password
                  </button>
                  <button
                    type="button"
                    onClick={() => {
                      setAdvocateLoginMethod("otp");
                      setError("");
                    }}
                    className={`pb-2.5 text-xs font-sans uppercase tracking-[0.12em] font-medium transition cursor-pointer border-b-2 ${
                      advocateLoginMethod === "otp"
                        ? "border-[#9a6a35] text-[#2a1c12]"
                        : "border-transparent text-[#85725f] hover:text-[#2a1c12]"
                    }`}
                  >
                    Bar Council OTP
                  </button>
                </div>

                {advocateLoginMethod === "password" ? (
                  <form onSubmit={handleEmailLoginSubmit} className="space-y-4">
                    <div className="space-y-1.5">
                      <label
                        htmlFor="advocate-login-email"
                        className="block text-xs font-sans uppercase tracking-[0.12em] font-medium text-[#5b4a3b]"
                      >
                        Advocate Email Address
                      </label>
                      <input
                        id="advocate-login-email"
                        type="email"
                        autoComplete="email"
                        placeholder="advocate@nyaysetu.in"
                        value={loginEmail}
                        onChange={(e) => setLoginEmail(e.target.value)}
                        className="flex h-11 w-full rounded-[2px] border border-[#e2d5c1] bg-[#fffaf2] px-3.5 py-2 text-sm text-[#2a1c12] placeholder:text-[#85725f]/60 transition-colors focus:border-[#9a6a35] focus:outline-none focus:ring-1 focus:ring-[#9a6a35]"
                        required
                      />
                    </div>

                    <div className="space-y-1.5">
                      <label
                        htmlFor="advocate-login-password"
                        className="block text-xs font-sans uppercase tracking-[0.12em] font-medium text-[#5b4a3b]"
                      >
                        Password
                      </label>
                      <input
                        id="advocate-login-password"
                        type="password"
                        autoComplete="current-password"
                        placeholder="••••••••••••"
                        value={loginPassword}
                        onChange={(e) => setLoginPassword(e.target.value)}
                        className="flex h-11 w-full rounded-[2px] border border-[#e2d5c1] bg-[#fffaf2] px-3.5 py-2 text-sm text-[#2a1c12] placeholder:text-[#85725f]/60 transition-colors focus:border-[#9a6a35] focus:outline-none focus:ring-1 focus:ring-[#9a6a35]"
                        required
                      />
                    </div>

                    {error && (
                      <div className="rounded-[2px] border border-[#c0392b]/30 bg-[#fdf2f0] p-3 text-xs text-[#c0392b] font-medium">
                        {error}
                      </div>
                    )}

                    <Button
                      type="submit"
                      variant="compound"
                      size="md"
                      fullWidth
                      isLoading={loading}
                    >
                      Login as Advocate
                    </Button>

                    <div className="flex items-center justify-between pt-1">
                      <button
                        type="button"
                        onClick={() => {
                          setLoginEmail("advocate@nyaysetu.in");
                          setLoginPassword("AdvocatePassword2026");
                          setError("");
                        }}
                        className="text-[11px] text-[#9a6a35] hover:underline cursor-pointer"
                      >
                        Quick-Fill Demo Advocate
                      </button>
                      <button
                        type="button"
                        onClick={() => switchMode("signup")}
                        className="text-[11px] font-semibold text-[#2a1c12] hover:text-[#9a6a35] cursor-pointer"
                      >
                        New advocate? Register →
                      </button>
                    </div>
                  </form>
                ) : !advocateOtpStep ? (
                  <form onSubmit={handleAdvocateOtpStart} className="space-y-4">
                    <div className="space-y-1.5">
                      <label className="block text-xs font-sans uppercase tracking-[0.12em] font-medium text-[#5b4a3b]">
                        State Bar Council Enrolment Number
                      </label>
                      <input
                        placeholder="e.g. KAR/1482/2014 or D/4521/2018"
                        value={barEnrolmentLogin}
                        onChange={(e) => setBarEnrolmentLogin(e.target.value.toUpperCase())}
                        className="flex h-11 w-full rounded-[2px] border border-[#e2d5c1] bg-[#fffaf2] px-3.5 py-2 text-sm font-mono text-[#2a1c12] placeholder:text-[#85725f]/60 transition-colors focus:border-[#9a6a35] focus:outline-none focus:ring-1 focus:ring-[#9a6a35]"
                        required
                      />
                    </div>

                    <div className="space-y-1.5">
                      <label className="block text-xs font-sans uppercase tracking-[0.12em] font-medium text-[#5b4a3b]">
                        Registered Mobile Number
                      </label>
                      <div className="relative">
                        <span className="absolute inset-y-0 left-0 flex items-center pl-3.5 text-sm font-semibold text-[#5b4a3b] font-mono">
                          +91
                        </span>
                        <input
                          placeholder="98450 12345"
                          value={advocatePhoneLogin}
                          onChange={(e) =>
                            setAdvocatePhoneLogin(e.target.value.replace(/[^\d\s]/g, ""))
                          }
                          className="flex h-11 w-full rounded-[2px] border border-[#e2d5c1] bg-[#fffaf2] pl-12 pr-4 py-2 text-sm text-[#2a1c12] placeholder:text-[#85725f]/60 transition-colors focus:border-[#9a6a35] focus:outline-none focus:ring-1 focus:ring-[#9a6a35]"
                          required
                        />
                      </div>
                    </div>

                    {error && (
                      <div className="rounded-[2px] border border-[#c0392b]/30 bg-[#fdf2f0] p-3 text-xs text-[#c0392b] font-medium">
                        {error}
                      </div>
                    )}

                    <Button
                      type="submit"
                      variant="compound"
                      size="md"
                      fullWidth
                      isLoading={loading}
                    >
                      Authenticate with Demo OTP
                    </Button>
                  </form>
                ) : (
                  <form onSubmit={handleAdvocateOtpSubmit} className="space-y-5">
                    <p className="text-xs sm:text-[13.5px] text-[#5b4a3b]">
                      Enter the 6-digit verification code (<strong className="font-mono">{DEMO_OTP}</strong>).
                    </p>
                    <div className="flex justify-between gap-2">
                      {advocateDigits.map((digit, i) => (
                        <input
                          key={i}
                          ref={(el) => {
                            advocateDigitRefs.current[i] = el;
                          }}
                          value={digit}
                          onChange={(e) => {
                            const val = e.target.value.replace(/\D/g, "");
                            const next = [...advocateDigits];
                            next[i] = val.slice(-1);
                            setAdvocateDigits(next);
                            if (val && i < 5) advocateDigitRefs.current[i + 1]?.focus();
                          }}
                          maxLength={1}
                          className="h-12 w-11 rounded-[2px] border border-[#e2d5c1] bg-[#fffaf2] text-center font-mono text-[20px] font-bold text-[#2a1c12] focus:border-[#9a6a35] focus:outline-none focus:ring-1 focus:ring-[#9a6a35]"
                        />
                      ))}
                    </div>

                    {error && (
                      <div className="rounded-[2px] border border-[#c0392b]/30 bg-[#fdf2f0] p-3 text-xs text-[#c0392b]">
                        {error}
                      </div>
                    )}

                    <Button
                      type="submit"
                      variant="compound"
                      size="md"
                      fullWidth
                      isLoading={loading}
                    >
                      Enter Advocate Workspace
                    </Button>
                  </form>
                )}

                <div className="mt-5 rounded-[2px] border border-[#e2d5c1] bg-[#ebe1d1]/30 p-3 text-xs text-[#5b4a3b] space-y-1">
                  <p className="font-semibold text-[#2a1c12] uppercase tracking-[0.08em] text-[11px]">
                    Bar Council of India Rule 36 Compliance
                  </p>
                  <p className="text-[11.5px] leading-relaxed">
                    Advocate listings are informative directories based on verified State Bar rolls and do not constitute advertising or solicitation.
                  </p>
                </div>
              </div>
            )}
          </div>

          {/* Statutory Helplines Strip */}
          <div className="mt-6 grid grid-cols-3 gap-2.5 text-center text-xs">
            <div className="border border-[#e2d5c1] bg-[#fffaf2] p-2.5 rounded-[2px]">
              <p className="font-mono font-bold text-[#2a1c12] text-sm">112</p>
              <p className="text-[10.5px] text-[#85725f] uppercase tracking-[0.06em]">Emergency</p>
            </div>
            <div className="border border-[#e2d5c1] bg-[#fffaf2] p-2.5 rounded-[2px]">
              <p className="font-mono font-bold text-[#2a1c12] text-sm">181</p>
              <p className="text-[10.5px] text-[#85725f] uppercase tracking-[0.06em]">Women Helpline</p>
            </div>
            <div className="border border-[#e2d5c1] bg-[#fffaf2] p-2.5 rounded-[2px]">
              <p className="font-mono font-bold text-[#2a1c12] text-sm">15100</p>
              <p className="text-[10.5px] text-[#85725f] uppercase tracking-[0.06em]">Free Legal Aid</p>
            </div>
          </div>
        </div>
      </main>

      {/* Footer Strip */}
      <footer className="w-full border-t border-[#e2d5c1] py-4 text-center text-xs text-[#85725f]">
        NyaySetu (न्यायसेतु) Bharat · Established 2026 · Bar Council of India Rule 36 Compliant
      </footer>

      {/* TERMS & PRIVACY MODAL */}
      <Modal
        isOpen={termsOpen}
        onClose={() => setTermsOpen(false)}
        title="Terms of Use and Statutory Privacy Policy"
        description="Plain-language summary of your legal rights on NyaySetu."
        size="md"
        footer={
          <Button variant="primary" size="sm" onClick={() => setTermsOpen(false)}>
            Acknowledge & Close
          </Button>
        }
      >
        <div className="space-y-4 text-xs sm:text-[13px] leading-relaxed text-[#5b4a3b]">
          <section className="space-y-1">
            <h4 className="font-semibold text-[#2a1c12] uppercase tracking-[0.08em] text-[11px]">
              1. Legal Information, Not Legal Advice
            </h4>
            <p>
              NyaySetu explains Indian statutes and helps you organize next steps. It does not act as your advocate,
              does not create an advocate–client relationship, and does not guarantee an outcome. For formal advice on your
              specific matter, speak to a verified advocate or free legal aid.
            </p>
          </section>

          <section className="space-y-1">
            <h4 className="font-semibold text-[#2a1c12] uppercase tracking-[0.08em] text-[11px]">
              2. Data Protection & DPDP Act, 2023
            </h4>
            <p>
              Your registration details, case facts, documents you upload, and messages you send are stored securely.
              Document and brief sharing is explicit, time-limited, and revocable.
            </p>
          </section>

          <section className="space-y-1">
            <h4 className="font-semibold text-[#2a1c12] uppercase tracking-[0.08em] text-[11px]">
              3. Emergency Situations
            </h4>
            <p>
              If someone is in immediate physical danger, call 112 directly. Do not wait for an automated online assessment.
            </p>
          </section>
        </div>
      </Modal>
    </div>
  );
}

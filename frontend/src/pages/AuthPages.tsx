import React, { useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import {
  ArrowLeft,
  CheckCircle2,
  Circle,
  Eye,
  EyeOff,
  KeyRound,
  LogIn,
  UserPlus,
} from "lucide-react";
import { useAuth } from "@/contexts/AuthContext";
import { useToast } from "@/contexts/ToastContext";
import { BrandLogo } from "@/components/common/BrandLogo";
import { isFirebaseClientConfigured } from "@/services/firebase";
import { extractApiError } from "@/services/api";

const PASSWORD_RULES = [
  { label: "At least 8 characters", test: (p: string) => p.length >= 8 },
  { label: "One uppercase letter (A-Z)", test: (p: string) => /[A-Z]/.test(p) },
  { label: "One lowercase letter (a-z)", test: (p: string) => /[a-z]/.test(p) },
  { label: "One number (0-9)", test: (p: string) => /\d/.test(p) },
  { label: "One special character (!@#$%^&*...)", test: (p: string) => /[^A-Za-z0-9\s]/.test(p) },
  { label: "No spaces", test: (p: string) => !/\s/.test(p) },
];

function formatAuthError(err: unknown): string {
  const raw = extractApiError(err);
  if (raw.includes("auth/invalid-credential") || raw.includes("auth/wrong-password") || raw.includes("auth/user-not-found")) {
    return "Invalid email or password. Please check your credentials or use Forgot Password.";
  }
  if (raw.includes("auth/email-already-in-use")) {
    return "An account with this email already exists. Try signing in instead.";
  }
  if (raw.includes("auth/network-request-failed")) {
    return "Network connectivity issue while contacting Firebase. Check your connection and try again.";
  }
  return raw;
}

const AuthShell: React.FC<{ title: string; subtitle: string; children: React.ReactNode }> = ({
  title,
  subtitle,
  children,
}) => (
  <div className="min-h-screen flex flex-col justify-center items-center p-4 mint-wave-bg">
    <div className="w-full max-w-md mb-6 flex items-center justify-between">
      <Link to="/" className="inline-flex items-center gap-1.5 text-xs font-semibold text-[#0D7A72] hover:underline">
        <ArrowLeft className="w-4 h-4" /> Back to Home
      </Link>
      <BrandLogo variant="auto" size="md" showTagline />
    </div>
    <div className="w-full max-w-md rounded-3xl bg-white/95 dark:bg-[#0C2220] p-8 shadow-glass border border-[#D4EDE8] dark:border-[#1B423F]">
      <h1 className="text-2xl font-extrabold text-[#0F172A] dark:text-white">{title}</h1>
      <p className="text-sm text-[#5B7083] dark:text-[#99F6E4]/80 mt-1 mb-6">{subtitle}</p>
      {children}
    </div>
  </div>
);

export const LoginPage: React.FC = () => {
  const { loginWithEmail, resendVerificationEmail, loginDevBypass, health } = useAuth();
  const { notify } = useToast();
  const navigate = useNavigate();

  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [showPassword, setShowPassword] = useState(false);
  const [needsVerify, setNeedsVerify] = useState(false);
  const [busy, setBusy] = useState(false);

  const handleEmailSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setNeedsVerify(false);
    setBusy(true);
    try {
      await loginWithEmail(email, password);
      notify("Welcome back to ZYRA!", "Signed in with persistent session cookie.", "success");
      navigate("/dashboard");
    } catch (err) {
      const msg = formatAuthError(err);
      if (msg.includes("EMAIL_NOT_VERIFIED")) {
        setNeedsVerify(true);
        notify("Email Verification Required", "Please click the verification link sent to your real email inbox first.", "info");
      } else {
        notify("Sign-in failed", msg, "error");
      }
    } finally {
      setBusy(false);
    }
  };

  const handleResendVerification = async () => {
    setBusy(true);
    try {
      await resendVerificationEmail(email, password);
      notify("Verification Email Sent", `Check ${email} (and Spam folder) for your verification link.`, "success");
    } catch (err) {
      notify("Could not resend verification", formatAuthError(err), "error");
    } finally {
      setBusy(false);
    }
  };

  const handleDevLogin = async () => {
    setBusy(true);
    try {
      await loginDevBypass(email.trim() || "organizer@zyra.local");
      notify("Local Dev Session Active", "Authenticated via development mode.", "info");
      navigate("/dashboard");
    } catch (err) {
      notify("Dev sign-in failed", extractApiError(err), "error");
    } finally {
      setBusy(false);
    }
  };

  return (
    <AuthShell title="Sign In" subtitle="Access your ZYRA workshop feedback workspace.">
      <form onSubmit={handleEmailSubmit} className="space-y-4">
        <div>
          <label className="block text-xs font-semibold text-[#0F172A] dark:text-[#CCFBF1] mb-1.5">Email Address</label>
          <input
            type="email"
            required
            value={email}
            onChange={(e) => setEmail(e.target.value)}
            placeholder="organizer@college.edu"
            className="w-full px-3.5 py-2.5 rounded-xl border border-[#D4EDE8] dark:border-[#1B423F] bg-[#F4FCFA] dark:bg-[#071615] text-sm focus:outline-none focus:ring-2 focus:ring-[#0D9488]"
          />
        </div>
        <div>
          <div className="flex justify-between items-center mb-1.5">
            <label className="text-xs font-semibold text-[#0F172A] dark:text-[#CCFBF1]">Password</label>
            <Link to="/forgot-password" className="text-xs text-[#0D9488] font-semibold hover:underline">
              Forgot password?
            </Link>
          </div>
          <div className="relative">
            <input
              type={showPassword ? "text" : "password"}
              required
              value={password}
              onChange={(e) => setPassword(e.target.value)}
              placeholder="••••••••"
              className="w-full px-3.5 py-2.5 pr-10 rounded-xl border border-[#D4EDE8] dark:border-[#1B423F] bg-[#F4FCFA] dark:bg-[#071615] text-sm focus:outline-none focus:ring-2 focus:ring-[#0D9488]"
            />
            <button
              type="button"
              onClick={() => setShowPassword((p) => !p)}
              aria-label={showPassword ? "Hide password" : "Show password"}
              className="absolute right-3 top-1/2 -translate-y-1/2 text-[#5B7083] hover:text-[#0F172A] dark:hover:text-white"
            >
              {showPassword ? <EyeOff className="w-4 h-4" /> : <Eye className="w-4 h-4" />}
            </button>
          </div>
        </div>
        <button
          type="submit"
          disabled={busy || !isFirebaseClientConfigured}
          className="w-full py-2.5 rounded-xl bg-electric-gradient text-white font-semibold text-sm flex items-center justify-center gap-2 shadow-lg shadow-teal-600/25 disabled:opacity-50"
        >
          <LogIn className="w-4 h-4" />
          {busy ? "Verifying..." : "Sign In"}
        </button>

        {needsVerify && (
          <div className="rounded-xl bg-amber-50 dark:bg-amber-950/30 border border-amber-300/60 p-3 text-xs text-amber-900 dark:text-amber-200 space-y-2">
            <p className="font-semibold">
              Your email address has not been verified yet. Click the verification link in your inbox, then sign in.
            </p>
            <button
              type="button"
              onClick={handleResendVerification}
              disabled={busy}
              className="px-3 py-1.5 rounded-lg bg-[#0D9488] text-white font-semibold"
            >
              Resend Verification Email
            </button>
          </div>
        )}
      </form>

      {health?.dev_auth_bypass && (
        <button
          type="button"
          onClick={handleDevLogin}
          disabled={busy}
          className="mt-4 w-full py-2 rounded-xl bg-[#0B5550]/10 dark:bg-[#14B8A6]/15 text-[#0B5550] dark:text-[#5EEAD4] text-xs font-semibold hover:bg-[#0B5550]/20 transition"
        >
          Continue in Local Dev Mode (Offline Fallback)
        </button>
      )}

      <p className="text-xs text-center text-[#5B7083] mt-6">
        Don&apos;t have an account?{" "}
        <Link to="/register" className="text-[#0D9488] font-semibold hover:underline">
          Create Workspace
        </Link>
      </p>
    </AuthShell>
  );
};

export const RegisterPage: React.FC = () => {
  const { registerWithEmail } = useAuth();
  const { notify } = useToast();
  const navigate = useNavigate();

  const [displayName, setDisplayName] = useState("");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [confirmPassword, setConfirmPassword] = useState("");
  const [showPassword, setShowPassword] = useState(false);
  const [verificationSentTo, setVerificationSentTo] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);

  const allRulesPassed = PASSWORD_RULES.every((r) => r.test(password));
  const passwordsMatch = password.length > 0 && password === confirmPassword;

  const handleEmailSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!allRulesPassed) {
      notify("Weak password", "Please satisfy all password security rules below.", "error");
      return;
    }
    if (!passwordsMatch) {
      notify("Passwords do not match", "Please confirm your password accurately.", "error");
      return;
    }
    setBusy(true);
    try {
      await registerWithEmail(email, password, displayName);
      setVerificationSentTo(email.trim());
      notify("Verify your real email inbox", `A verification link has been sent to ${email.trim()}.`, "success");
    } catch (err) {
      notify("Registration failed", formatAuthError(err), "error");
    } finally {
      setBusy(false);
    }
  };

  if (verificationSentTo) {
    return (
      <AuthShell title="Verify Your Email" subtitle="Confirming this email address truly exists in the real world.">
        <div className="space-y-4">
          <div className="rounded-2xl bg-[#F4FCFA] dark:bg-[#071615] border border-[#CBE7E1] dark:border-[#1B423F] p-4 text-xs sm:text-sm space-y-2">
            <p className="font-bold text-[#094D48] dark:text-[#5EEAD4]">Verification link sent!</p>
            <p className="text-[#5B7083] dark:text-[#CCFBF1]/80 leading-relaxed">
              We sent an activation link to <strong>{verificationSentTo}</strong>. Open your inbox, click the verification link, and then sign in to ZYRA.
            </p>
          </div>
          <Link
            to="/login"
            className="w-full py-2.5 rounded-xl bg-electric-gradient text-white font-semibold text-sm flex items-center justify-center gap-2"
          >
            Continue to Sign In
          </Link>
        </div>
      </AuthShell>
    );
  }

  return (
    <AuthShell title="Create Account" subtitle="Start transforming open-ended feedback into intelligence with ZYRA.">
      <form onSubmit={handleEmailSubmit} className="space-y-4">
        <div>
          <label className="block text-xs font-semibold mb-1.5">Full Name</label>
          <input
            type="text"
            required
            value={displayName}
            onChange={(e) => setDisplayName(e.target.value)}
            placeholder="Jayalakshmi"
            className="w-full px-3.5 py-2.5 rounded-xl border border-[#D4EDE8] dark:border-[#1B423F] bg-[#F4FCFA] dark:bg-[#071615] text-sm"
          />
        </div>
        <div>
          <label className="block text-xs font-semibold mb-1.5">Work / Academic Email</label>
          <input
            type="email"
            required
            value={email}
            onChange={(e) => setEmail(e.target.value)}
            placeholder="organizer@university.edu"
            className="w-full px-3.5 py-2.5 rounded-xl border border-[#D4EDE8] dark:border-[#1B423F] bg-[#F4FCFA] dark:bg-[#071615] text-sm"
          />
        </div>
        <div>
          <label className="block text-xs font-semibold mb-1.5">Password</label>
          <div className="relative">
            <input
              type={showPassword ? "text" : "password"}
              required
              value={password}
              onChange={(e) => setPassword(e.target.value)}
              placeholder="Create a strong password"
              className="w-full px-3.5 py-2.5 pr-10 rounded-xl border border-[#D4EDE8] dark:border-[#1B423F] bg-[#F4FCFA] dark:bg-[#071615] text-sm"
            />
            <button
              type="button"
              onClick={() => setShowPassword((p) => !p)}
              aria-label={showPassword ? "Hide password" : "Show password"}
              className="absolute right-3 top-1/2 -translate-y-1/2 text-[#5B7083] hover:text-[#0F172A] dark:hover:text-white"
            >
              {showPassword ? <EyeOff className="w-4 h-4" /> : <Eye className="w-4 h-4" />}
            </button>
          </div>
          <div className="mt-2.5 grid grid-cols-1 sm:grid-cols-2 gap-1.5 text-[11px]">
            {PASSWORD_RULES.map((rule) => {
              const ok = rule.test(password);
              return (
                <div
                  key={rule.label}
                  className={`flex items-center gap-1.5 ${
                    ok ? "text-[#16A34A] font-medium" : "text-[#5B7083]"
                  }`}
                >
                  {ok ? <CheckCircle2 className="w-3.5 h-3.5 shrink-0" /> : <Circle className="w-3.5 h-3.5 shrink-0" />}
                  <span>{rule.label}</span>
                </div>
              );
            })}
          </div>
        </div>
        <div>
          <label className="block text-xs font-semibold mb-1.5">Confirm Password</label>
          <input
            type={showPassword ? "text" : "password"}
            required
            value={confirmPassword}
            onChange={(e) => setConfirmPassword(e.target.value)}
            placeholder="Re-enter password"
            className="w-full px-3.5 py-2.5 rounded-xl border border-[#D4EDE8] dark:border-[#1B423F] bg-[#F4FCFA] dark:bg-[#071615] text-sm"
          />
          {confirmPassword.length > 0 && !passwordsMatch && (
            <p className="text-[11px] text-[#E35D6A] mt-1">Passwords do not match.</p>
          )}
        </div>
        <button
          type="submit"
          disabled={busy || !isFirebaseClientConfigured || !allRulesPassed || !passwordsMatch}
          className="w-full py-2.5 rounded-xl bg-electric-gradient text-white font-semibold text-sm flex items-center justify-center gap-2 disabled:opacity-50"
        >
          <UserPlus className="w-4 h-4" />
          {busy ? "Creating account..." : "Register"}
        </button>
      </form>

      <p className="text-xs text-center text-[#5B7083] mt-6">
        Already registered?{" "}
        <Link to="/login" className="text-[#0D9488] font-semibold hover:underline">
          Sign In
        </Link>
      </p>
    </AuthShell>
  );
};

export const ForgotPasswordPage: React.FC = () => {
  const { resetPassword } = useAuth();
  const { notify } = useToast();
  const [email, setEmail] = useState("");
  const [sent, setSent] = useState(false);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    try {
      await resetPassword(email);
      setSent(true);
      notify("Reset email sent", "Check your inbox for password reset instructions.", "success");
    } catch (err) {
      notify("Could not send reset email", formatAuthError(err), "error");
    }
  };

  return (
    <AuthShell title="Reset Password" subtitle="Receive a Firebase password reset link in your email.">
      {sent ? (
        <div className="rounded-xl bg-emerald-50 dark:bg-emerald-950/30 border border-emerald-400/40 p-4 text-sm text-emerald-800 dark:text-emerald-200">
          Password reset instructions have been sent to <strong>{email}</strong>.
        </div>
      ) : (
        <form onSubmit={handleSubmit} className="space-y-4">
          <div>
            <label className="block text-xs font-semibold mb-1.5">Registered Email</label>
            <input
              type="email"
              required
              value={email}
              onChange={(e) => setEmail(e.target.value)}
              className="w-full px-3.5 py-2.5 rounded-xl border border-[#D4EDE8] dark:border-[#1B423F] bg-[#F4FCFA] dark:bg-[#071615] text-sm"
            />
          </div>
          <button
            type="submit"
            disabled={!isFirebaseClientConfigured}
            className="w-full py-2.5 rounded-xl bg-electric-gradient text-white font-semibold text-sm flex items-center justify-center gap-2 disabled:opacity-50"
          >
            <KeyRound className="w-4 h-4" /> Send Reset Link
          </button>
        </form>
      )}
      <p className="text-xs text-center text-[#5B7083] mt-6">
        <Link to="/login" className="text-[#0D9488] font-semibold hover:underline">
          Back to Sign In
        </Link>
      </p>
    </AuthShell>
  );
};

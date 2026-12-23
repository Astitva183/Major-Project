import {
  createContext,
  useContext,
  useEffect,
  useState,
  useRef,
  type ReactNode,
} from "react";
import { account, AccountError, type Session } from "../api/account";

const channel =
  typeof BroadcastChannel === "undefined"
    ? null
    : new BroadcastChannel("career-account");

export const AccountContext = createContext<{
  session: Session | null;
  refresh: () => Promise<void>;
  loading: boolean;
}>({ session: null, refresh: async () => {}, loading: true });

export function AccountProvider({ children }: { children: ReactNode }) {
  const [session, setSession] = useState<Session | null>(null);
  const [loading, setLoading] = useState(true);
  const latest = useRef(0);
  async function refresh() {
    const request = ++latest.current;
    try {
      const next = await account<Session | null>("session", null);
      if (request === latest.current) setSession(next);
    } catch (e) {
      if (request !== latest.current) return;
      setSession(null);
      if (!(e instanceof AccountError && e.status === 401)) throw e;
    } finally {
      if (request === latest.current) setLoading(false);
    }
  }
  useEffect(() => {
    void refresh().catch(() => {});
  }, []);
  useEffect(() => {
    if (!channel) return;
    channel.onmessage = () => location.reload();
    return () => {
      channel.onmessage = null;
    };
  }, []);
  useEffect(() => {
    if (!session) return;
    let handle: number;
    const reset = () => {
      clearTimeout(handle);
      handle = window.setTimeout(
        () => location.reload(),
        Math.max(1000, Math.min(1800000, session.expires * 1000 - Date.now())),
      );
    };
    reset();
    const expired = () => location.reload();
    window.addEventListener("private-activity", reset);
    window.addEventListener("private-expired", expired);
    return () => {
      clearTimeout(handle);
      window.removeEventListener("private-activity", reset);
      window.removeEventListener("private-expired", expired);
    };
  }, [session]);
  return (
    <AccountContext.Provider value={{ session, refresh, loading }}>
      {children}
    </AccountContext.Provider>
  );
}

export function notifyTabs() {
  channel?.postMessage("changed");
}

export function Save({
  path,
  body,
  label,
}: {
  path: string;
  body: unknown;
  label: string;
}) {
  const { session } = useContext(AccountContext);
  const [status, setStatus] = useState("");
  const [busy, setBusy] = useState(false);
  if (!session?.storage)
    return (
      <a className="save-hint" href="#dashboard">
        {session ? "Enable storage" : "Sign in"} to {label.toLowerCase()}
      </a>
    );
  async function save() {
    setBusy(true);
    setStatus("");
    try {
      await account(path, session, body);
      setStatus("Saved to dashboard.");
    } catch (e) {
      setStatus(e instanceof Error ? e.message : "Unable to save.");
    } finally {
      setBusy(false);
    }
  }
  return (
    <div className="account-actions">
      <button type="button" className="button" disabled={busy} onClick={save}>
        {busy ? "Saving…" : label}
      </button>
      <span role="status">{status}</span>
    </div>
  );
}

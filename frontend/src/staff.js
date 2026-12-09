import { useEffect, useState } from "react";
import { getStaff } from "./api.js";

// Who is signed in on the staff side. Re-renders when they sign in or out.
export function useStaff() {
  const [s, setS] = useState(getStaff);
  useEffect(() => {
    const on = () => setS(getStaff());
    window.addEventListener("staff-change", on);
    window.addEventListener("storage", on);
    return () => { window.removeEventListener("staff-change", on); window.removeEventListener("storage", on); };
  }, []);
  return s?.user || null;
}

// Which roles may open which staff page.
export const PAGE_ROLES = {
  staff: ["officer", "admin", "investigator"],
  officer: ["officer", "admin"],
  admin: ["admin"],
  investigator: ["investigator"],
};
export const HOME_FOR = { officer: "officer", admin: "admin", investigator: "investigator" };

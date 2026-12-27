// page.tsx - Redirects root visitors directly to the Arvo ERP sign-in screen.
import { redirect } from "next/navigation";

export default function RootPage() {
  redirect("/login");
}

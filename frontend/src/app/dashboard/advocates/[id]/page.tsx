import { AdvocateProfile } from "@/components/dashboard/advocate-profile";

export default async function Dossier({ params }: { params: Promise<{id: string}> }) {
  const { id } = await params;
  return <AdvocateProfile id={id} dashboard />;
}

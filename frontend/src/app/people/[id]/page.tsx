import { Container } from "@/components/layout/container";
import { AdvocateProfile } from "@/components/dashboard/advocate-profile";

export default async function PublicProfile({ params }: { params: Promise<{id: string}> }) {
  const { id } = await params;
  return <Container className="py-16"><AdvocateProfile id={id} /></Container>;
}

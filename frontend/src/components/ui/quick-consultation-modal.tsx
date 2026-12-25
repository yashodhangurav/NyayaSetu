"use client";

import Link from "next/link";
import { Modal } from "./modal";

interface QuickConsultationModalProps {
  isOpen: boolean;
  onClose: () => void;
  defaultPractice?: string;
  defaultPartner?: string;
}

export function QuickConsultationModal({ isOpen, onClose }: QuickConsultationModalProps) {
  return <Modal isOpen={isOpen} onClose={onClose} title="Request a consultation"
    description="Choose an advocate from the current directory to review their practice details and request a time.">
    <Link href="/people" onClick={onClose} className="inline-block bg-[#2a1c12] px-4 py-2 text-[#fffaf2]">Browse advocates</Link>
  </Modal>;
}

import { GridBackground } from "@/components/shared/GridBackground";
import { LiveResearchExperience } from "@/components/shared/LiveResearchExperience";

export default function ResearchPage() {
  return (
    <main className="relative min-h-screen overflow-x-clip bg-[#09090B] text-white">
      <GridBackground />
      <LiveResearchExperience />
    </main>
  );
}

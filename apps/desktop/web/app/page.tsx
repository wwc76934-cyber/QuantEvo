import { Suspense } from "react";
import { AppShell } from "@/components/AppShell";
import { Workbench } from "@/components/quantevo/Workbench";
import { I18nProvider } from "@/hooks/useI18n";

export default function Home() {
  return (
    <Suspense>
      <I18nProvider waitForLocale>
        <Workbench>
          <AppShell />
        </Workbench>
      </I18nProvider>
    </Suspense>
  );
}

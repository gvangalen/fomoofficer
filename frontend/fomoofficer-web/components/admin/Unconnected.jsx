"use client";

import { useTranslation } from "@/app/providers/I18nProvider";
import { Laptop, Monitor } from "lucide-react";
import Link from "next/link";
import { adminRoutes } from "@/lib/adminRoutes.mjs";
import styles from "./AdminShell.module.css";

export default function Unconnected({ section }) {
  const { t } = useTranslation();
  const copy = t.adminShell;
  const development = section === "development";
  const Icon = development ? Monitor : Laptop;
  return <div className={styles.page}>
    <div className={styles.heading}><h1>{copy[section]}</h1></div>
    <section className={styles.card}>
      <div className={styles.title}><Icon aria-hidden="true" /><h2>{copy.offline}</h2></div>
      <p>{development ? copy.developmentHint : copy.workplacesHint}</p>
      <Link href={development ? adminRoutes.workplaces : adminRoutes.today} className={styles.more} prefetch={false}>
        {development ? copy.workplaces : copy.today}
      </Link>
    </section>
  </div>;
}

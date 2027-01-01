"use client";

import { useEffect, useState } from "react";
import Link from "next/link";
import { ArrowRight, Activity, BrainCircuit, FileText, Users, ShieldCheck, Mail } from "lucide-react";
import { useTranslation } from "@/app/providers/I18nProvider";
import { fetchCfoQualityOverview } from "@/lib/api/cfoQuality";
import { qualityCount, qualityPercent } from "@/lib/cfoQualityPresentation.mjs";
import { adminRoutes } from "@/lib/adminRoutes.mjs";
import styles from "@/components/admin/AdminShell.module.css";

const sections = [["support", Mail], ["ai", BrainCircuit], ["telemetry", Activity], ["users", Users], ["logs", FileText]];

function ReviewSummary() {
  const { t, locale } = useTranslation();
  const copy = t.adminShell;
  const quality = t.adminCfoQuality;
  const [result, setResult] = useState(null);
  const [version, setVersion] = useState(0);
  useEffect(() => {
    const controller = new AbortController();
    fetchCfoQualityOverview({ dataset: "qa", days: 90 }, { signal: controller.signal }).then(
      (data) => {
        if (!controller.signal.aborted) setResult(data?.availability?.reviews === "available" ? data : { error: true });
      },
      () => { if (!controller.signal.aborted) setResult({ error: true }); },
    );
    return () => controller.abort();
  }, [version]);

  const reviews = result?.reviews;
  const assessed = qualityCount(reviews?.fully_assessed_questions);
  const passed = qualityCount(reviews?.all_four_pass_questions);
  const selected = qualityCount(reviews?.selected_questions);
  const score = qualityPercent(passed, assessed, locale);
  const weeks = (Array.isArray(result?.trends) ? result.trends : []).filter((row) =>
    /^\d{4}-W\d{2}$/.test(row?.iso_week) && qualityCount(row.reviews?.selected_questions) > 0
  ).slice(-4).reverse();
  return <section className={styles.card} aria-labelledby="admin-qa-activity">
    <h2 id="admin-qa-activity">{copy.activity}</h2>
    <p className={styles.caption}>{quality.datasets.qa} · {quality.days[90]}</p>
    {!result ? <p role="status">{quality.loading}</p> :
      result.error || selected === null ? <div role="alert">
        <p>{copy.unavailable}</p>
        <button className={styles.retry} onClick={() => { setResult(null); setVersion((v) => v + 1); }}>{quality.retry}</button>
      </div> : selected === 0 ? <p>{copy.empty}</p> : <>
        <div className={styles.metric}>
          <strong>{score ?? quality.unassessed}</strong>
          {score && <span>{passed} / {assessed}</span>}
        </div>
        <p>{copy.four}</p>
        {assessed !== null && assessed <= selected && <p className={styles.coverage}><b>{assessed} / {selected}</b> {copy.coverage}</p>}
        {weeks.length > 0 && <ul className={styles.timeline}>
          {weeks.map(({ iso_week, reviews: row }) => {
            const rate = qualityPercent(row.all_four_pass_questions, row.fully_assessed_questions, locale);
            return <li key={iso_week}>
              <span>{iso_week}</span>
              <strong>{rate ? <>{row.all_four_pass_questions} / {row.fully_assessed_questions} · {rate}</> : quality.unassessed}</strong>
            </li>;
          })}
        </ul>}
      </>}
    <Link href={adminRoutes.qa} prefetch={false} className={styles.more}>{copy.qaLink}<ArrowRight size={17} /></Link>
  </section>;
}

export default function AdministrationHome() {
  const { t, locale } = useTranslation();
  const copy = t.adminShell;
  const [today, setToday] = useState(null);
  useEffect(() => {
    const update = () => setToday(new Intl.DateTimeFormat(locale, { dateStyle: "full" }).format(new Date()));
    update();
    document.addEventListener("visibilitychange", update);
    return () => document.removeEventListener("visibilitychange", update);
  }, [locale]);
  return <div className={styles.page}>
    <div className={styles.heading}><h1>{copy.heading}</h1><span>{today}</span></div>
    <div className={styles.columns}>
      <div className={styles.stack}>
        <section className={styles.card}>
          <div className={styles.title}><ShieldCheck aria-hidden="true" size={25} /><h2>{copy.quality}</h2></div>
          <p>{t.adminCfoQuality.subtitle}</p>
          <p className={styles.note}>{copy.reviewNote}</p>
          <Link className={styles.primary} href={adminRoutes.quality} prefetch={false}>{copy.quality}<ArrowRight size={19} /></Link>
        </section>
        <section className={styles.card}>
          <h2>{copy.management}</h2>
          {sections.map(([key, Icon]) => <Link key={key} className={styles.row} prefetch={false} href={adminRoutes[key]}>
            <Icon size={20} aria-hidden="true" /><span><b>{copy[key]}</b><small>{copy[key + "Hint"]}</small></span>
            <ArrowRight size={17} aria-hidden="true" />
          </Link>)}
        </section>
      </div>
      <div className={styles.stack}>
        <ReviewSummary />
        <Link href={adminRoutes.workplaces} className={styles.future} prefetch={false}>
          <span>{copy.workplaces}</span><strong>{copy.offline}</strong><ArrowRight size={18} />
        </Link>
      </div>
    </div>
  </div>;
}

import type { ReactNode } from "react";
import styles from "./PagePlaceholder.module.css";

interface PagePlaceholderProps {
  title: string;
  children?: ReactNode;
}

/** Тимчасова заглушка сторінки, яку замінять окремі задачі. */
export function PagePlaceholder({ title, children }: PagePlaceholderProps) {
  return (
    <section className={styles.placeholder}>
      <header className={styles.heading}>
        <p className={styles.eyebrow}>Chess Hub</p>
        <h1>{title}</h1>
      </header>
      <div className={styles.card}>
        {children ?? <p>Сторінка в розробці.</p>}
      </div>
    </section>
  );
}

import { useEffect, useRef } from "react";
import styles from "./MoveList.module.css";

export interface MoveListProps {
  movesSan: string[];
}

export function MoveList({ movesSan }: MoveListProps) {
  const listRef = useRef<HTMLDivElement | null>(null);

  useEffect(() => {
    if (listRef.current) {
      listRef.current.scrollTop = listRef.current.scrollHeight;
    }
  }, [movesSan.length]);

  const pairs: Array<{ number: number; white: string; black?: string }> = [];
  for (let i = 0; i < movesSan.length; i += 2) {
    pairs.push({
      number: i / 2 + 1,
      white: movesSan[i],
      black: movesSan[i + 1],
    });
  }

  return (
    <div className={styles.container}>
      <div className={styles.header}>Історія ходів</div>
      <div ref={listRef} className={styles.list}>
        {pairs.length === 0 ? (
          <p className={styles.empty}>Ходів ще немає</p>
        ) : (
          pairs.map((pair) => (
            <div key={pair.number} className={styles.row}>
              <span className={styles.moveNumber}>{pair.number}.</span>
              <span>{pair.white}</span>
              <span>{pair.black ?? ""}</span>
            </div>
          ))
        )}
      </div>
    </div>
  );
}

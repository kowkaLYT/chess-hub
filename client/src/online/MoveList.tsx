import { useEffect, useRef } from "react";
import s from "./Online.module.css";

export function MoveList({ moves }: { moves: string[] }) {
  const list = useRef<HTMLOListElement>(null);
  useEffect(() => {
    if (list.current) list.current.scrollTop = list.current.scrollHeight;
  }, [moves.length]);
  return (
    <section className={s.history}>
      <h2>Історія ходів</h2>
      {moves.length === 0 ? (
        <p>Ходів ще немає</p>
      ) : (
        <ol ref={list}>
          {moves.map(
            (move, index) =>
              index % 2 === 0 && (
                <li key={index}>
                  <span>{index / 2 + 1}.</span>
                  <b>{move}</b>
                  <b>{moves[index + 1]}</b>
                </li>
              ),
          )}
        </ol>
      )}
    </section>
  );
}

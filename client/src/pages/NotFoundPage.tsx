import { Link } from "react-router-dom";
import { PagePlaceholder } from "../components/PagePlaceholder/PagePlaceholder";

export default function NotFoundPage() {
  return (
    <PagePlaceholder title="Сторінку не знайдено">
      <Link to="/">На головну</Link>
    </PagePlaceholder>
  );
}

import Link from "next/link";

import { SHOP } from "@/shared/config/shop";

/** Ukrainian 404: a broken product or collection link must not lose the customer. */
export default function NotFound() {
  return (
    <div className="mx-auto max-w-xl px-4 py-20 text-center sm:px-6">
      <span className="balloon-icon mx-auto h-[84px] w-[72px] text-4xl" aria-hidden="true">
        🎈
      </span>
      <h1 className="mt-5 font-display text-[clamp(28px,5vw,40px)] font-bold tracking-tight">
        Ця сторінка полетіла
      </h1>
      <p className="mt-3 text-lg text-ink/80">
        Такої композиції або підбірки вже немає. Можливо, її зібрали на замовлення — але в каталозі
        є ще понад 200 ідей для свята.
      </p>
      <div className="mt-8 flex flex-wrap justify-center gap-3">
        <Link
          href="/kulky"
          className="inline-flex h-12 items-center rounded-full bg-rose-deep px-6 font-bold text-white transition hover:bg-ink"
        >
          До каталогу
        </Link>
        <a
          href={`tel:${SHOP.phone}`}
          className="inline-flex h-12 items-center rounded-full bg-accent-soft px-6 font-bold text-rose-ink"
        >
          Зателефонувати
        </a>
      </div>
      <p className="mt-6 text-muted">
        Шукаєте щось конкретне? Напишіть нам в{" "}
        <a
          href={SHOP.instagramUrl}
          target="_blank"
          rel="noreferrer"
          className="font-semibold text-rose-ink underline"
        >
          Instagram
        </a>{" "}
        — зберемо під ваш запит.
      </p>
    </div>
  );
}

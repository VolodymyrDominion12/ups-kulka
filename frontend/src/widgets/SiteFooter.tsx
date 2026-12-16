import Link from "next/link";

import { SHOP } from "@/shared/config/shop";

import { Logo } from "./SiteHeader";

export function SiteFooter() {
  return (
    <footer className="border-t border-line bg-gradient-to-b from-accent-soft to-lavender pb-24 pt-14 text-ink/80 sm:pb-14">
      <div className="mx-auto grid max-w-6xl gap-8 px-4 sm:grid-cols-[1.4fr_1fr_1fr] sm:px-6">
        <div>
          <Logo />
          <p className="mt-3 max-w-[36ch]">
            Повітряні кульки для свят, сюрпризів і просто гарного настрою. {SHOP.city}.
          </p>
        </div>
        <div className="grid content-start gap-2">
          <h2 className="mb-1 text-[15px] font-bold text-rose-deep">Контакти</h2>
          <a href={`tel:${SHOP.phone}`} className="hover:text-rose-deep hover:underline">
            {SHOP.phoneLabel}
          </a>
          <a href={SHOP.instagramUrl} target="_blank" rel="noreferrer" className="hover:text-rose-deep hover:underline">
            Instagram {SHOP.instagramHandle}
          </a>
        </div>
        <div className="grid content-start gap-2">
          <h2 className="mb-1 text-[15px] font-bold text-rose-deep">Покупцям</h2>
          <Link href="/kulky" className="hover:text-rose-deep hover:underline">
            Каталог
          </Link>
          <Link href="/nashi-roboty" className="hover:text-rose-deep hover:underline">
            Наші роботи
          </Link>
          <Link href="/dostavka" className="hover:text-rose-deep hover:underline">
            Доставка й оплата
          </Link>
          <Link href="/kontakty" className="hover:text-rose-deep hover:underline">
            Контакти
          </Link>
          <Link href="/pro-nas" className="hover:text-rose-deep hover:underline">
            Про нас
          </Link>
        </div>
      </div>
    </footer>
  );
}

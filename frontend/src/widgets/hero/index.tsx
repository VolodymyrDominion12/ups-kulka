import type { HomeBannerOut, HomeSlideOut, ProductOut } from "@/shared/api/storefront";
import { buildSlides } from "@/shared/lib/slides";

import { HeroBalloons } from "./HeroBalloons";
import { HeroImage } from "./HeroImage";
import { HeroRibbon } from "./HeroRibbon";
import { HeroSlider } from "./HeroSlider";
import { HeroSplit } from "./HeroSplit";

/**
 * The home hero. With slider slides (specs/018-home-slider) it is the slider, and an active
 * holiday campaign becomes its first slide. Without slides it is the single hero picked by the
 * campaign layout, as before (specs/017-home-banners). The promo ribbon sits above either.
 */
export function Hero({
  banner,
  showcase,
  slides = [],
}: {
  banner: HomeBannerOut;
  showcase: ProductOut[];
  slides?: HomeSlideOut[];
}) {
  let content: React.ReactNode;
  if (slides.length > 0) {
    content = <HeroSlider slides={buildSlides(slides, banner, showcase)} />;
  } else if (banner.layout === "image" && banner.image) {
    content = <HeroImage banner={banner} />;
  } else if (banner.layout === "split" && banner.image) {
    content = <HeroSplit banner={banner} />;
  } else {
    content = <HeroBalloons banner={banner} showcase={showcase} />;
  }

  return (
    <>
      <HeroRibbon banner={banner} />
      {content}
    </>
  );
}

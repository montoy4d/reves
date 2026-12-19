<!-- Fondo de Reves: matriz de puntos que se desvanece, un brillo granate que respira
     y una franja diagonal muy tenue. Con vida, sin ruido. -->
<div class="bg" aria-hidden="true">
  <div class="dots"></div>
  <div class="sheen"></div>
  <div class="glow low"></div>
  <div class="glow high"></div>
  <div class="vignette"></div>
</div>

<style>
  .bg { position: fixed; inset: 0; z-index: 0; pointer-events: none; overflow: hidden; background: var(--bg); }
  .dots {
    position: absolute; inset: 0;
    background-image: radial-gradient(var(--dot) 1px, transparent 1.5px);
    background-size: 24px 24px;
    -webkit-mask-image: radial-gradient(ellipse 75% 65% at 78% 8%, #000 0%, rgba(0,0,0,.35) 45%, transparent 78%);
    mask-image: radial-gradient(ellipse 75% 65% at 78% 8%, #000 0%, rgba(0,0,0,.35) 45%, transparent 78%);
  }
  .sheen {
    position: absolute; inset: -20%;
    background: linear-gradient(118deg, transparent 46%, rgba(224, 52, 63, 0.045) 50%, transparent 54%);
  }
  .glow { position: absolute; border-radius: 50%; filter: blur(80px); }
  .glow, .sheen { opacity: var(--glow); }
  .low {
    width: 760px; height: 520px; left: -260px; bottom: -300px;
    background: radial-gradient(closest-side, rgba(143, 29, 38, 0.55), transparent);
    animation: breathe 16s ease-in-out infinite alternate;
  }
  .high {
    width: 460px; height: 320px; right: -140px; top: -180px;
    background: radial-gradient(closest-side, rgba(224, 52, 63, 0.14), transparent);
    animation: drift 22s ease-in-out infinite alternate;
  }
  .vignette { position: absolute; inset: 0; background: radial-gradient(ellipse at center, transparent 55%, var(--vig)); }
  @keyframes breathe { from { opacity: calc(var(--glow) * .7); transform: scale(1); } to { opacity: var(--glow); transform: scale(1.08) translate(30px, -16px); } }
  @keyframes drift { from { transform: translate(0, 0); } to { transform: translate(-60px, 24px); } }
</style>

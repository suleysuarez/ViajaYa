import logo from '../assets/images/viajaya-logo-400.webp'

const navLinks = [40, 64, 72]
const destinationCards = [0, 1, 2, 3, 4, 5]
const benefitCards = [0, 1, 2]

export function SessionSkeleton() {
  return (
    <div className="session-skeleton">
      <div
        className="session-skeleton__status"
        role="status"
        aria-live="polite"
      >
        <span className="session-skeleton__spinner" aria-hidden="true" />
        <span>Verificando tu sesión de forma segura…</span>
      </div>

      <div className="session-skeleton__page" aria-hidden="true">
        <header className="session-skeleton__header">
          <div className="session-skeleton__nav">
            <span className="session-skeleton__brand">
              <img src={logo} alt="" width={180} height={60} />
            </span>

            <div className="session-skeleton__links">
              {navLinks.map((width) => (
                <span
                  key={width}
                  className="sk sk--link"
                  style={{ width }}
                />
              ))}

              <span className="sk sk--signin" />
              <span className="sk sk--cta" />
            </div>

            <span className="sk sk--menu" />
          </div>
        </header>

        <div className="session-skeleton__body">
          <section className="session-skeleton__hero">
            <span className="session-skeleton__hero-image" />

            <div className="session-skeleton__wrap">
              <div className="session-skeleton__hero-copy">
                <span className="sk sk--eyebrow" />
                <span className="sk sk--title" />
                <span className="sk sk--title sk--title--short" />
                <span className="sk sk--paragraph" />
                <span className="sk sk--paragraph sk--paragraph--short" />
              </div>
            </div>
          </section>

          <div className="session-skeleton__wrap">
            <section className="session-skeleton__finder">
              <span className="sk sk--heading" />

              <div className="session-skeleton__form">
                <div className="session-skeleton__field">
                  <span className="sk sk--label" />
                  <span className="sk sk--input" />
                </div>

                <span className="sk sk--swap" />

                <div className="session-skeleton__field">
                  <span className="sk sk--label" />
                  <span className="sk sk--input" />
                </div>

                <div className="session-skeleton__field session-skeleton__field--date">
                  <span className="sk sk--label" />
                  <span className="sk sk--input" />
                </div>

                <span className="sk sk--submit" />
              </div>
            </section>

            <section className="session-skeleton__section">
              <span className="sk sk--eyebrow" />
              <span className="sk sk--title sk--title--section" />
              <span className="sk sk--paragraph" />

              <div className="session-skeleton__cards">
                {destinationCards.map((card) => (
                  <div className="session-skeleton__card" key={card}>
                    <span className="sk sk--icon" />

                    <span className="session-skeleton__card-copy">
                      <span className="sk sk--label" />
                      <span className="sk sk--card-title" />
                    </span>

                    <span className="sk sk--arrow" />
                  </div>
                ))}
              </div>

              <span className="sk sk--more" />
            </section>

            <section className="session-skeleton__benefits">
              {benefitCards.map((card) => (
                <div className="session-skeleton__benefit" key={card}>
                  <span className="sk sk--icon sk--icon--small" />
                  <span className="sk sk--benefit-title" />
                  <span className="sk sk--paragraph" />
                  <span className="sk sk--paragraph sk--paragraph--short" />
                </div>
              ))}
            </section>
          </div>
        </div>

        <footer className="session-skeleton__footer">
          <span className="sk sk--footer" />
          <span className="sk sk--footer sk--footer--wide" />
        </footer>
      </div>
    </div>
  )
}

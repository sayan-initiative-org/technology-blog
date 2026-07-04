export function SiteFooter() {
  const year = new Date().getFullYear()

  return (
    <footer className="border-t bg-background mt-auto">
      <div className="container flex h-14 items-center justify-center">
        <p className="text-sm text-muted-foreground">
          &copy; {year} Banerjee Speaks<sup className="text-[0.55em] font-normal align-super ml-0.5">India</sup>. All rights reserved.
        </p>
      </div>
    </footer>
  )
}

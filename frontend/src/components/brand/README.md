# FinSightBrandLogo

Reusable React component for the official FinSight AI brand identity.

## Available layouts

- `horizontal`: horizontal logo lock-up.
- `stacked`: vertically stacked logo lock-up.

## Background variants

- `light`: logo variant intended for light surfaces.
- `dark`: logo variant intended for dark surfaces.

## Usage

Import the component using the relative path appropriate to the consuming file:

```tsx
import FinSightBrandLogo from "<relative-path>/FinSightBrandLogo";

<FinSightBrandLogo background="light" layout="horizontal" width={260} />
```

## Local assets

The SVG assets are served from `frontend/public/brand/`.

The component references them using the `/brand/` public URL path.

## Dependencies

No additional dependencies are required beyond the existing React setup.

## Integration status

This component is additive and reusable.
It is not automatically wired into the existing application shell.

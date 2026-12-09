# Ashe’s workbench

I build software for the things on my desk. A drawer in my lab has an address you can scan. My PC can give two co-op players a monitor each. And when a coding session needs my attention, Lain has something to say.

<img src="./assets/lain.svg" width="100%" alt="Lain in her bear hood types beside a green CRT. Her five project messages are transcribed below." />

<details>
<summary>Read Lain’s transmissions</summary>

- I live on Ashe’s desktop. When a coding session needs a reply, I perk up.
- Ashe built a virtual scope for the electronics portal. I could watch that trace all day.
- One PC, two survivors. Ashe’s co-op launcher gives each player a screen of their own.
- Ashe built a companion for a little desk robot. It handles speech locally.
- Ashe modeled MarkerMate’s tubes in 3D. They hold markers and stick to the whiteboard with magnets.

</details>

## Hardware, systems and interfaces

- **Computer hardware.** I work with multi-monitor PCs and input devices. At my workbench, I tune the bed mesh on my K1C and keep its printer configuration under version control. [K1C configuration](https://github.com/ash3-e/k1c-backup)
- **3D design.** For MarkerMate, I modeled modular tubes that hold dry-erase markers and attach to a whiteboard through a magnetic mount. I laid out batches of tubes and mounts for 3D printing.
- **Systems engineering.** My C# launcher gives two Left 4 Dead 2 players separate 16:9 views from one Windows PC. One player uses a keyboard and mouse, the other a gyro controller. On exit, the launcher restores the desktop layout. [Co-op launcher](https://github.com/ash3-e/l4d2-multimonitor-splitscreen-coop)
- **Back-end design.** In Omnikeep, one address ties a drawer’s map outline to its inventory row and printed QR label. Edits sync across devices, and the cache refreshes the records that changed. [Explore Omnikeep](https://ash3-e.github.io/database/landing.html)
- **Front-end UI and HMI design.** I built the virtual oscilloscope in my Analog & Digital Portal. On Windows, I gave Lain a different way to show machine state. She changes expression and speaks when a coding session needs a reply. [Electronics portal](https://ash3-e.github.io/analog-and-digital-portal/) · [Lain Pet](https://github.com/ash3-e/lain-pet)

**Three of my personal builds** grew out of things I wanted to use myself. I tuned my own 3D printer, prototyped a launcher that reacts to my phone’s hinge without closing open apps, and worked on a desk robot whose Windows companion handles voice input and speech locally.

## Contribution oscilloscope

<picture>
  <source media="(max-width: 600px)" srcset="https://raw.githubusercontent.com/ash3-e/ash3-e/main/assets/contributions-mobile.svg" />
  <img src="./assets/contributions.svg" width="100%" alt="Green phosphor oscilloscope replaying daily GitHub contributions. The lower trace shows the full 30-day history." />
</picture>

The upper trace replays the last 30 complete days on my public GitHub calendar. A busier day gives the wave more amplitude. A quiet day leaves a flat line. The lower trace keeps the whole month in view as the cursor moves. [Read the daily counts](./assets/contributions.md)

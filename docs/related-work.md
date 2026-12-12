# Related work

Initial public literature and repository survey. These are references, not dependencies. Device-specific compatibility and licences must be checked before reusing any code.

| Project | Relevant work | Difference from this investigation |
|---|---|---|
| [RedTrigger](https://github.com/zampierilucas/RedTrigger) | System-wide shoulder triggers, raw F7/F8 events and game-mode handling | Uses Shizuku; reports vendor interception of normal key delivery |
| [Redmagic-Trigger-Bridge](https://github.com/austineyoung2000/Redmagic-Trigger-Bridge) | Maps NX809J shoulder keys to multitouch contacts | Root companion module; different model |
| [Redmagic-11-Toolbox](https://github.com/austineyoung2000/Redmagic-11-Toolbox) | Extensive cooling, RGB and shoulder-trigger control; detailed LED reverse-engineering reports | Root-oriented; tested on NX809J |
| [RM-11-Pro-Hardware-Mapping](https://github.com/cmfnels/RM-11-Pro-Hardware-Mapping) | Identifies ColorfulLightService for logo and shoulder LEDs | RedMagic 11 Pro hardware mapping; root-oriented |
| [Red-Magic](https://github.com/DoganM95/Red-Magic) | Earlier LED settings-based control, including nubia_media_lamp_mode | Older model-specific settings interface |
| [RedMagic8SPro-LineageOS technical report](https://github.com/Kyworn/RedMagic8SPro-LineageOS/blob/master/TECHNICAL_REPORT.md) | Documents the vendor lighting Binder interface and hardware architecture | NX729J custom-ROM research |

## Research contribution and open questions

The current project focuses on Z2571N / P830F01 with Android 16. Its immediate contribution is a documented, physically tested preview command using the shell UID, a model-specific effect and colour catalogue, and candidate native trigger callback metadata. Existing work establishes that these general areas are not novel. The goal of direct ordinary-app access without a permanent privileged service is not yet proven; no claim of being the first project to achieve it is made. The survey did not establish a prior implementation specifically for the Z2571N using the same API without a privileged runtime. This is not proof that none exists.

Further work: compare transaction signatures with the hardware-mapping and toolbox projects; investigate RedTrigger's vendor input interception and alternatives; inspect published code and licences before adopting anything. Preserve independent experimental evidence and attribute any subsequent reuse.

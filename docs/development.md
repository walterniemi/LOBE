# Local development

Requires Node.js 22 or newer. No npm install is needed for the initial shell.

```sh
npm test
npm run dev
```

Open http://127.0.0.1:8851/ on the development computer. The server intentionally binds to loopback and serves only known assets. Use a local browser's device emulation first; real-device networking or a native build requires an explicit development setup.

Choose Play, select a level and assistance, and press Preview session. The adapter returns preview settings only. The seven navigation destinations are present; only Play has interactive setup. There is no playable chess engine, real student data, native package, account or billing integration.

## Board preview update
The preview now serves all 12 original piece SVGs locally. Flip board rotates the visual position and coordinates; it does not make a move. Navigation sits at the bottom and the marketing header/footer are removed. Use browser device emulation at common widths (320, 375, 390, 430 CSS px). Tests cover board orientation and the existing mock contract; browser and real-device testing are separate.

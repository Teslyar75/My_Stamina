/** Окна радио, проигрывателя и читалки: аккаунт, «Все приложения», «Поделиться». Открывает их useAccount().show(). */
import React from "react";
import { Text } from "react-native";
import { AccountForm, AllApps, Button, ShareApp, Sheet, type Props } from "./parts";
import { useAccount } from "./store";
import { text } from "./texts";

export function StarWindows(p: Props) {
  const { window, show } = useAccount();
  const close = () => show(null);
  return (
    <>
      <Sheet {...p} open={window === "account"} title={text(p.lang, "account")} onClose={close}><Account {...p} /></Sheet>
      <Sheet {...p} open={window === "share"} title={text(p.lang, "share_title")} onClose={close}><ShareApp {...p} /></Sheet>
      <Sheet {...p} open={window === "apps"} title={text(p.lang, "apps")} onClose={close}><AllApps {...p} /></Sheet>
    </>
  );
}

function Account(p: Props) {
  const { server, profile, setServer, enter, exit, show } = useAccount();
  const { lang, look } = p;
  if (!profile) {
    return (
      <AccountForm
        {...p} server={server} setServer={setServer} onApps={() => show("apps")} onLater={() => show(null)}
        enter={async (mode, form) => { await enter(mode, form); show("apps"); }}
      />
    );
  }
  return (
    <>
      <Text style={{ color: look.text, fontSize: 18, fontWeight: "800" }}>{text(lang, "signed", profile.nickname)}</Text>
      {profile.rank || profile.xp ? (
        <Text style={{ color: look.accent, fontSize: 15, fontWeight: "700" }}>{profile.rank ? text(lang, "xp", profile.rank, profile.xp) : `${profile.xp} XP`}</Text>
      ) : null}
      <Text style={{ color: look.muted, fontSize: 13 }}>{server}</Text>
      <Button main look={look} label={text(lang, "apps")} onPress={() => show("apps")} />
      <Button look={look} label={text(lang, "logout")} onPress={exit} />
    </>
  );
}

import { Alert, Platform, type AlertButton } from "react-native";

/** Alert.alert в браузере ничего не показывает: там спрашиваем окном браузера. */
export function showAlert(title: string, message?: string, buttons?: AlertButton[]): void {
  if (Platform.OS !== "web") {
    Alert.alert(title, message, buttons);
    return;
  }
  const text = message ? `${title}\n\n${message}` : title;
  const action = buttons?.find((b) => b.style !== "cancel");
  if (!action) window.alert(text);
  else if (window.confirm(text)) action.onPress?.();
}

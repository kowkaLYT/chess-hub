import { useState } from "react";

import type { UsersApi } from "../../api/users";

import AccountSettings from "../../components/AccountSettings/AccountSettings";

import { useProfile } from "../../hooks/useProfile";
import { useAccountSettings } from "../../hooks/useAccountSettings";

import Profile from "./Profile";
import styles from "./Profile.module.css";

interface ProfilePageProps {
  api: UsersApi;
  userId?: string;
  refreshUser: () => Promise<void>;
  logout: () => void | Promise<void>;
  onDeactivated: () => void;
}

export default function ProfilePage(
  props: ProfilePageProps,
) {
  return (
    <ProfileContent
      key={props.userId ?? "me"}
      {...props}
    />
  );
}

function ProfileContent({
  api,
  userId,
  refreshUser,
  logout,
  onDeactivated,
}: ProfilePageProps) {
  const [showSettings, setShowSettings] =
    useState(false);

  const profile = useProfile(api, userId);

  const account = useAccountSettings({
    api,
    refreshUser,
    logout,
    onUserUpdated: profile.updateUser,
    onDeactivated,
  });

  function openSettings() {
    setShowSettings(true);
    window.scrollTo(0, 0);
  }

  function closeSettings() {
    setShowSettings(false);
    window.scrollTo(0, 0);
  }

  if (
    showSettings &&
    profile.isOwnProfile &&
    profile.user &&
    "email" in profile.user
  ) {
    return (
      <AccountSettings
        user={profile.user}
        onUpdate={account.updateProfile}
        onChangePassword={account.changePassword}
        onDeactivate={account.deactivateAccount}
        onBack={closeSettings}
      />
    );
  }

  return (
    <>
      <Profile
        user={profile.user}
        stats={profile.stats}
        history={profile.history}
        isOwnProfile={profile.isOwnProfile}
        isLoading={profile.isLoading}
        isHistoryLoading={profile.isHistoryLoading}
        error={profile.error}
        onPageChange={profile.setOffset}
        onSettingsClick={
          profile.isOwnProfile
            ? openSettings
            : undefined
        }
      />

      {!profile.isLoading &&
        !profile.error &&
        profile.historyError && (
          <div
            className={styles.historyError}
            role="alert"
          >
            <p>{profile.historyError}</p>

            <button
              type="button"
              onClick={profile.reload}
            >
              Спробувати ще раз
            </button>
          </div>
        )}
    </>
  );
}

import React from 'react';
import { useSelector } from 'react-redux';
import Sidebar from './Sidebar';
import Topbar from './Topbar';
import { selectSidebarOpen } from '../../store/slices/uiSlice';
import styles from './Layout.module.css';

export default function Layout({ children }) {
  const sidebarOpen = useSelector(selectSidebarOpen);

  return (
    <div className={`${styles.layout} ${sidebarOpen ? styles.sidebarOpen : styles.sidebarClosed}`}>
      <Sidebar />
      <div className={styles.main}>
        <Topbar />
        <main className={styles.content}>{children}</main>
      </div>
    </div>
  );
}

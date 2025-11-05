import React from 'react';
import { NavLink } from 'react-router-dom';
import styled from 'styled-components';

const Nav = styled.nav`
  background: #2c3e50;
  padding: 0 20px;
  box-shadow: 0 2px 4px rgba(0, 0, 0, 0.1);
`;

const NavContainer = styled.div`
  max-width: 1400px;
  margin: 0 auto;
  display: flex;
  align-items: center;
  justify-content: space-between;
`;

const Logo = styled.div`
  color: #ecf0f1;
  font-size: 1.5rem;
  font-weight: 700;
  padding: 15px 0;
`;

const NavLinks = styled.div`
  display: flex;
  gap: 0;
`;

const StyledNavLink = styled(NavLink)`
  color: #bdc3c7;
  text-decoration: none;
  padding: 20px 15px;
  font-weight: 500;
  transition: all 0.2s;
  border-bottom: 3px solid transparent;

  &:hover {
    color: #ecf0f1;
    background: rgba(52, 73, 94, 0.8);
  }

  &.active {
    color: #3498db;
    border-bottom-color: #3498db;
  }
`;

const Navbar = () => {
  return (
    <Nav>
      <NavContainer>
        <Logo>FinTech Demo Portal</Logo>
        <NavLinks>
          <StyledNavLink to="/dashboard">Dashboard</StyledNavLink>
          <StyledNavLink to="/accounts">Accounts</StyledNavLink>
          <StyledNavLink to="/transactions">Transactions</StyledNavLink>
          <StyledNavLink to="/payments">Payments</StyledNavLink>
          <StyledNavLink to="/cards">Cards</StyledNavLink>
          <StyledNavLink to="/loans">Loans</StyledNavLink>
        </NavLinks>
      </NavContainer>
    </Nav>
  );
};

export default Navbar;